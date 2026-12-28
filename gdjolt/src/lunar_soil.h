#ifndef GDJOLT_LUNAR_SOIL_H
#define GDJOLT_LUNAR_SOIL_H

// Solo deformável, no estilo do SCM do Chrono: uma grade de células de 1 cm no
// chão, cada uma com a sua memória. Compartilhado entre o banco (rover_probe) e
// o nó do Godot (JoltRover).
//
//   pressão  (Bekker)          σ = (k_c/b + k_φ) · s^n
//   cisalha  (Janosi-Hanamoto) τ = (c + σ·tan φ) · (1 − e^(−j/K))
//
// s é o afundamento da célula e j o quanto aquele ponto da BORDA DA RODA já
// escorregou desde que tocou o chão. O j mora na roda (RimShear) e não na
// célula, como em Wong e Reece: guardado no chão, uma roda patinando no lugar
// acumularia sem fim e a tração em patinação alta saía até 80% acima da conta.
// O afundamento é plástico: a célula guarda a parte que não volta, e é isso
// que deixa o sulco e faz a roda de trás andar em chão já compactado.
//
// A roda NÃO colide com o terreno rígido: quem a segura é este solo. A pressão
// age na direção radial da roda, então a parte da frente do contato empurra
// para trás — a resistência de compactação aparece sozinha, sem termo extra.
//
// Garras (Grouser): opcionais e desligadas por padrão. Entram como média no
// contato, não uma a uma; só mexem no cisalhamento. Fontes e limites em
// results/garras/README.md.
//
// Fora do modelo: solo empurrado para os lados e para a frente (bulldozing) e a
// dependência das constantes com a gravidade.

#include <Jolt/Jolt.h>

#include <Jolt/Math/Quat.h>
#include <Jolt/Math/Vec3.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <memory>
#include <vector>

namespace gdjolt {

/// Projeto do LRV: Carrier, "Lunar Soil Simulation and Trafficability
/// Parameters" (LPI/USRA). Lá em N e cm; aqui em SI.
struct SoilParams {
	float n = 1.0f;
	float k_c = 1.4e3f;     // N/m²  (0,14 N/cm²)
	float k_phi = 8.2e5f;   // N/m³  (0,82 N/cm³)
	float cohesion = 170.f; // Pa    (0,017 N/cm²)
	float phi_deg = 35.0f;
	float shear_K = 0.0178f; // m    (1,78 ± 0,76 cm)
	// Numéricos, sem significado físico medido.
	float elastic = 1.0e7f;     // Pa/m, volta elástica ao descarregar
	float damp_normal = 2.0e4f; // Pa·s/m
	float damp_shear = 2.0e3f;  // Pa·s/m
};

/// Relevo: grade quadrada de alturas, com os mesmos triângulos que o
/// HeightFieldShape do Jolt e a malha do Godot (diagonal de (0,0) a (1,1)).
struct Terrain {
	int count = 512;
	float cell = 0.1f;
	std::vector<float> h; // [iz * count + ix]

	float Origin() const { return -0.5f * cell * (count - 1); }
	float At(int ix, int iz) const { return h[(size_t)iz * count + ix]; }

	void Sample(float x, float z, float &out_h, JPH::Vec3 &out_n) const {
		const float fx = std::clamp((x - Origin()) / cell, 0.0f, count - 1.001f);
		const float fz = std::clamp((z - Origin()) / cell, 0.0f, count - 1.001f);
		const int ix = (int)fx, iz = (int)fz;
		const float u = fx - ix, v = fz - iz;
		const float h00 = At(ix, iz), h11 = At(ix + 1, iz + 1);
		float dx, dz;
		if (u > v) {
			const float h10 = At(ix + 1, iz);
			dx = h10 - h00;
			dz = h11 - h10;
		} else {
			const float h01 = At(ix, iz + 1);
			dx = h11 - h01;
			dz = h01 - h00;
		}
		out_h = h00 + u * dx + v * dz;
		out_n = JPH::Vec3(-dx / cell, 1.0f, -dz / cell).Normalized();
	}
};

/// Garras retas, da largura da roda. Altura ou número zero é roda lisa.
struct Grouser {
	enum Model { kBekker, kArc };
	float height = 0.0f; // m, além do aro
	int count = 0;
	Model model = kBekker;

	bool On() const { return height > 0.0f && count > 0; }

	/// Menor número de garras em que sempre há uma nova entrando no solo antes
	/// de o aro tocar solo não cortado (Skonieczny et al., IROS 2012).
	static float MinCount(float r, float h, float z, float slip) {
		const float hh = h / r, d = 1.0f - z / r;
		const float gap = std::sqrt((1 + hh) * (1 + hh) - d * d) - std::sqrt(std::max(0.0f, 1 - d * d));
		return 2.0f * JPH::JPH_PI * (1.0f - slip) / gap;
	}
};

/// O que a garra muda no contato de uma roda, num sub-passo.
struct GrouserEffect {
	float cohesion = 1.0f, friction = 1.0f; // fatores do limite c + σ·tan φ
	float shear = 1.0f;                     // fator da tensão inteira
	float radius = 0.0f;                    // m, onde o cisalhamento age
};

struct WheelContact {
	JPH::Vec3 force = JPH::Vec3::sZero();
	JPH::Vec3 torque = JPH::Vec3::sZero(); // em torno do centro da roda
	float normal_load = 0.0f;              // N, ao longo da normal do terreno
	float sinkage = 0.0f;                  // m, a maior entre as células
	int cells = 0;
};

/// Escorregamento acumulado de cada ponto da borda, em faixas de ângulo e de
/// largura: componente tangencial e axial.
struct RimShear {
	static constexpr int kAng = 120, kLat = 8;
	float jt[kAng][kLat] = {}, ja[kAng][kLat] = {};
};

class DeformableSoil {
public:
	static constexpr int kTile = 64;

	DeformableSoil(const Terrain *terrain, const SoilParams &p, float cell = 0.01f) :
			mTerrain(terrain), mP(p), mCell(cell) {
		const float size = terrain->cell * (terrain->count - 1);
		mTiles = (int)std::ceil(size / (cell * kTile));
		mData.resize((size_t)mTiles * mTiles);
		mDirty.assign(mData.size(), 0);
		mTan = std::tan(JPH::DegreesToRadians(p.phi_deg));
	}

	float CellSize() const { return mCell; }
	int CellsPerSide() const { return mTiles * kTile; }
	int TilesPerSide() const { return mTiles; }
	std::vector<uint8_t> &Dirty() { return mDirty; }

	/// Afundamento permanente da célula (m).
	float Rut(int cx, int cz) const {
		if (cx < 0 || cz < 0 || cx >= CellsPerSide() || cz >= CellsPerSide()) {
			return 0.0f;
		}
		const auto &t = mData[(size_t)(cz / kTile) * mTiles + cx / kTile];
		return t ? t[(cz % kTile) * kTile + cx % kTile] : 0.0f;
	}

	/// Força do solo sobre uma roda cilíndrica de raio r e largura b.
	/// O cilindro tem o eixo em Y no referencial de `rot`. Uma vez por sub-passo.
	WheelContact Wheel(JPH::Vec3Arg center, JPH::QuatArg rot, JPH::Vec3Arg vel,
			JPH::Vec3Arg omega, float r, float b, float dt, RimShear &rim, const Grouser &grouser = Grouser()) {
		return grouser.On() ? Contact<true>(center, rot, vel, omega, r, b, dt, rim, grouser)
							: Contact<false>(center, rot, vel, omega, r, b, dt, rim, grouser);
	}

private:
	// A roda lisa é compilada à parte, sem nenhuma conta da garra. Com um `if`
	// comum o compilador fundia multiplicações e somas (FMA) de outro jeito e a
	// saída da roda lisa mudava na 11ª casa.
	template <bool kLugs>
	WheelContact Contact(JPH::Vec3Arg center, JPH::QuatArg rot, JPH::Vec3Arg vel,
			JPH::Vec3Arg omega, float r, float b, float dt, RimShear &rim, [[maybe_unused]] const Grouser &grouser) {
		using namespace JPH;
		WheelContact out;
		const Vec3 axis = rot.RotateAxisY(), ex = rot.RotateAxisX(), ez = rot.RotateAxisZ();
		[[maybe_unused]] GrouserEffect ge;
		if constexpr (kLugs) {
			ge = Effect(grouser, center, axis, vel, omega, r, b);
		}
		AdvanceRim<kLugs>(center, axis, ex, ez, vel, omega, r, b, dt, rim, ge.radius);
		const float reach = std::sqrt(r * r + 0.25f * b * b);
		const float org = mTerrain->Origin();
		const int x0 = (int)std::floor((center.GetX() - reach - org) / mCell);
		const int x1 = (int)std::floor((center.GetX() + reach - org) / mCell);
		const int z0 = (int)std::floor((center.GetZ() - reach - org) / mCell);
		const int z1 = (int)std::floor((center.GetZ() + reach - org) / mCell);
		const int side = CellsPerSide();
		const float k = mP.k_c / b + mP.k_phi;

		for (int cz = std::max(z0, 0); cz <= std::min(z1, side - 1); ++cz) {
			for (int cx = std::max(x0, 0); cx <= std::min(x1, side - 1); ++cx) {
				const float x = org + (cx + 0.5f) * mCell, z = org + (cz + 0.5f) * mCell;
				float h;
				Vec3 n;
				mTerrain->Sample(x, z, h, n);
				const Vec3 q = Vec3(x, h, z) - center;
				const float u = q.Dot(axis);
				// Peso da célula na lateral da roda: some aos poucos, para a largura
				// efetiva não pular quando a roda anda meia célula de lado.
				const float w = std::clamp((0.5f * b - std::abs(u)) / mCell + 0.5f, 0.0f, 1.0f);
				if (w <= 0.0f) {
					continue;
				}
				const Vec3 qp = q - u * axis;
				const float C = qp.LengthSq() - r * r;
				if (C >= 0.0f) {
					continue; // superfície original fora da roda: sem contato
				}
				// Quanto descer ao longo da normal até sair da roda por baixo.
				const Vec3 np = n - n.Dot(axis) * axis;
				const float A = np.LengthSq();
				if (A < 1.0e-4f) {
					continue;
				}
				const float B = qp.Dot(np);
				const float s = (B + std::sqrt(B * B - A * C)) / A;
				const Vec3 radial = (qp - s * np) / r;
				const float cosang = -radial.Dot(n);
				if (cosang < 0.2f) {
					continue;
				}

				float &plastic = Touch(cx, cz);

				const Vec3 arm = r * radial + u * axis;
				const Vec3 v = vel + omega.Cross(arm);

				const float yield = k * std::pow(s, mP.n);
				float sigma = mP.elastic * (s - plastic);
				if (sigma > yield) {
					sigma = yield;
					plastic = s - sigma / mP.elastic;
					mDirty[(size_t)(cz / kTile) * mTiles + cx / kTile] = 1;
				} else {
					sigma -= mP.damp_normal * v.Dot(n);
				}
				if (sigma <= 0.0f) {
					continue; // roda acima do fundo do sulco
				}

				// Escorregamento da borda sobre o solo, no plano tangente à roda.
				Vec3 vt = v - v.Dot(radial) * radial;
				if constexpr (kLugs) {
					const Vec3 vs = vel + omega.Cross(ge.radius * radial + u * axis);
					vt = vs - vs.Dot(radial) * radial;
				}
				const float ang = std::atan2(radial.Dot(ez), radial.Dot(ex));
				const Vec3 tangent = axis.Cross(radial);
				float jt, ja;
				LookupRim(rim, ang, u / b, jt, ja);
				const Vec3 j = jt * tangent + ja * axis;
				const float jl = j.Length();
				float tmax = mP.cohesion + sigma * mTan;
				if constexpr (kLugs) {
					tmax = mP.cohesion * ge.cohesion + sigma * mTan * ge.friction;
				}
				Vec3 tau = -mP.damp_shear * vt;
				if (jl > 1.0e-7f) {
					tau -= (tmax * (1.0f - std::exp(-jl / mP.shear_K)) / jl) * j;
				}
				const float tl = tau.Length();
				if (tl > tmax) {
					tau *= tmax / tl;
				}
				if constexpr (kLugs) {
					tau *= ge.shear;
				}

				// Área da célula sobre a superfície da roda.
				const float dA = w * mCell * mCell / (n.GetY() * cosang);
				const Vec3 f = dA * (tau - sigma * radial);
				out.force += f;
				out.torque += arm.Cross(f);
				if constexpr (kLugs) {
					out.torque += dA * ((ge.radius - r) * radial).Cross(tau);
				}
				out.normal_load += f.Dot(n);
				out.sinkage = std::max(out.sinkage, s);
				++out.cells;
			}
		}
		return out;
	}

	/// Dois modelos publicados. kBekker: o corte desce para o plano das pontas e
	/// ganha as faces laterais do bloco de solo preso entre as garras. kArc: a
	/// correção empírica do RoverDevKit, sem mecanismo.
	GrouserEffect Effect(const Grouser &g, JPH::Vec3Arg center, JPH::Vec3Arg axis, JPH::Vec3Arg vel,
			JPH::Vec3Arg omega, float r, float b) const {
		using namespace JPH;
		GrouserEffect e;
		e.radius = r;
		if (g.model == Grouser::kArc) {
			e.shear = 1.0f + std::min(g.count * g.height / (2.0f * JPH_PI * r), 0.6f);
			return e;
		}
		float h;
		Vec3 n;
		mTerrain->Sample(center.GetX(), center.GetZ(), h, n);
		const float z = std::clamp(r - (center.GetY() - h) * n.GetY(), 0.0f, r);
		const float rim = omega.Dot(axis) * r;
		float slip = 0.0f; // parada ou freada: o pior caso para o espaçamento
		if (std::abs(rim) >= 0.002f) {
			slip = std::clamp(1.0f - vel.Dot(axis.Cross(n)) / rim, 0.0f, 0.95f);
		}
		// A subida em reta até o número mínimo é suposição; o mínimo é publicado.
		const float E = std::min(1.0f, g.count / Grouser::MinCount(r, g.height, z, slip));
		e.cohesion = 1.0f + E * 2.0f * g.height / b;
		e.friction = 1.0f + E * 0.64f * (g.height / b) * std::atan(b / g.height);
		e.radius = r + E * 0.5f * g.height; // Lopez-Arreguin 2019, λ = 0,5
		return e;
	}

	/// Leva cada ponto da borda um passo adiante: em contato, soma o que
	/// escorregou; fora dele, zera.
	template <bool kLugs>
	void AdvanceRim(JPH::Vec3Arg center, JPH::Vec3Arg axis, JPH::Vec3Arg ex, JPH::Vec3Arg ez,
			JPH::Vec3Arg vel, JPH::Vec3Arg omega, float r, float b, float dt, RimShear &rim, [[maybe_unused]] float shear_r) const {
		using namespace JPH;
		const float org = mTerrain->Origin();
		for (int a = 0; a < RimShear::kAng; ++a) {
			const float ang = 2.0f * JPH_PI * a / RimShear::kAng;
			const Vec3 radial = std::cos(ang) * ex + std::sin(ang) * ez;
			const Vec3 tangent = axis.Cross(radial);
			for (int l = 0; l < RimShear::kLat; ++l) {
				bool touching = false;
				const Vec3 arm = r * radial + (((l + 0.5f) / RimShear::kLat - 0.5f) * b) * axis;
				if (radial.GetY() < 0.2f) {
					const Vec3 at = center + arm;
					float h;
					Vec3 n;
					mTerrain->Sample(at.GetX(), at.GetZ(), h, n);
					const float s = (h - at.GetY()) * n.GetY();
					// Com o sulco da célula mais próxima, sem interpolar, a vizinha
					// mais funda zerava o acúmulo na entrada do contato.
					touching = s > 0.0f && s >= 0.8f * SmoothRut((at.GetX() - org) / mCell, (at.GetZ() - org) / mCell);
				}
				if (touching) {
					Vec3 v = vel + omega.Cross(arm);
					if constexpr (kLugs) {
						v += omega.Cross((shear_r - r) * radial);
					}
					rim.jt[a][l] += dt * v.Dot(tangent);
					rim.ja[a][l] += dt * v.Dot(axis);
				} else {
					rim.jt[a][l] = rim.ja[a][l] = 0.0f;
				}
			}
		}
	}

	/// Sulco interpolado; coordenadas em células, com o centro da célula em +0,5.
	float SmoothRut(float x, float z) const {
		const float fx = x - 0.5f, fz = z - 0.5f;
		const int ix = (int)std::floor(fx), iz = (int)std::floor(fz);
		const float u = fx - ix, v = fz - iz;
		return (1 - v) * ((1 - u) * Rut(ix, iz) + u * Rut(ix + 1, iz)) +
				v * ((1 - u) * Rut(ix, iz + 1) + u * Rut(ix + 1, iz + 1));
	}

	static void LookupRim(const RimShear &rim, float ang, float lat, float &jt, float &ja) {
		float fa = ang * RimShear::kAng / (2.0f * JPH::JPH_PI);
		if (fa < 0.0f) {
			fa += RimShear::kAng;
		}
		const int a0 = (int)fa % RimShear::kAng, a1 = (a0 + 1) % RimShear::kAng;
		const float t = fa - std::floor(fa);
		const int l = std::clamp((int)((lat + 0.5f) * RimShear::kLat), 0, RimShear::kLat - 1);
		jt = (1 - t) * rim.jt[a0][l] + t * rim.jt[a1][l];
		ja = (1 - t) * rim.ja[a0][l] + t * rim.ja[a1][l];
	}

	/// Afundamento permanente da célula.
	float &Touch(int cx, int cz) {
		auto &t = mData[(size_t)(cz / kTile) * mTiles + cx / kTile];
		if (!t) {
			t = std::make_unique<float[]>(kTile * kTile);
		}
		return t[(cz % kTile) * kTile + cx % kTile];
	}

	const Terrain *mTerrain;
	SoilParams mP;
	float mCell, mTan;
	int mTiles;
	std::vector<std::unique_ptr<float[]>> mData;
	std::vector<uint8_t> mDirty;
};

} // namespace gdjolt

#endif // GDJOLT_LUNAR_SOIL_H
