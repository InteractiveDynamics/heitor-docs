#ifndef GDJOLT_LUNAR_TERRAIN_H
#define GDJOLT_LUNAR_TERRAIN_H

// Relevo e pedras da cena lunar. É um terreno SINTÉTICO: crateras com tamanhos
// em lei de potência e perfil raso (as pequenas, na Lua, são bem gastas) sobre um
// ruído suave. Não é um lugar real nem um mapa do LRO.

#include "lunar_soil.h"

#include <random>

namespace gdjolt {

enum class TerrainKind { Flat, Moon, Ramp, Rocks };

struct Rock {
	JPH::Vec3 pos;
	float radius;
	uint32_t seed;
};

namespace detail {

inline float Hash2(int x, int z, uint32_t seed) {
	uint32_t h = (uint32_t)x * 374761393u + (uint32_t)z * 668265263u + seed * 2246822519u;
	h = (h ^ (h >> 13)) * 1274126177u;
	return ((h ^ (h >> 16)) & 0xffffff) / (float)0xffffff * 2.0f - 1.0f;
}

inline float Noise2(float x, float z, uint32_t seed) {
	const int ix = (int)std::floor(x), iz = (int)std::floor(z);
	float u = x - ix, v = z - iz;
	u = u * u * u * (u * (6 * u - 15) + 10);
	v = v * v * v * (v * (6 * v - 15) + 10);
	const float a = Hash2(ix, iz, seed), b = Hash2(ix + 1, iz, seed);
	const float c = Hash2(ix, iz + 1, seed), d = Hash2(ix + 1, iz + 1, seed);
	return (1 - v) * ((1 - u) * a + u * b) + v * ((1 - u) * c + u * d);
}

} // namespace detail

/// O rover nasce em (0, 0), olhando para +z.
inline void MakeTerrain(TerrainKind kind, float ramp_deg, uint32_t seed, Terrain &t, std::vector<Rock> &rocks) {
	using namespace JPH;
	t.h.assign((size_t)t.count * t.count, 0.0f);
	rocks.clear();
	std::mt19937 rng(seed);
	auto uni = [&rng](float a, float b) { return a + (b - a) * (rng() / 4294967296.0f); };

	struct Crater { float x, z, R, depth; };
	std::vector<Crater> craters;
	const float half = -t.Origin();
	if (kind == TerrainKind::Moon) {
		// Duas à vista de quem nasce, para ter para onde ir.
		craters.push_back({ 5.5f, 9.0f, 4.0f, 0.95f });
		craters.push_back({ -4.2f, 5.0f, 1.6f, 0.34f });
		for (int i = 0; i < 230; ++i) {
			const float R = 0.35f * std::pow(uni(0.002f, 1.0f), -1.0f / 2.2f);
			Crater c{ uni(-half, half), uni(-half, half), std::min(R, 5.0f), 0 };
			c.depth = 2.0f * c.R * uni(0.04f, 0.12f);
			if (std::hypot(c.x, c.z) > 1.35f * c.R + 1.6f) {
				craters.push_back(c);
			}
		}
	}

	for (int iz = 0; iz < t.count; ++iz) {
		for (int ix = 0; ix < t.count; ++ix) {
			const float x = t.Origin() + ix * t.cell, z = t.Origin() + iz * t.cell;
			float h = 0.0f;
			if (kind == TerrainKind::Moon) {
				h += 0.55f * detail::Noise2(x / 14, z / 14, seed) + 0.13f * detail::Noise2(x / 5, z / 5, seed + 1) +
						0.035f * detail::Noise2(x / 1.7f, z / 1.7f, seed + 2) + 0.010f * detail::Noise2(x / 0.55f, z / 0.55f, seed + 3);
				for (const Crater &c : craters) {
					const float d2 = (x - c.x) * (x - c.x) + (z - c.z) * (z - c.z);
					if (d2 > 9 * c.R * c.R) {
						continue;
					}
					const float d = std::sqrt(d2) / c.R, rim = 0.25f * c.depth;
					// Tigela que encosta na borda com tangente suave, e ejeta que cai com d³.
					h += d < 1 ? -c.depth + (c.depth + rim) * d * d * (1.6f - 0.6f * d * d)
							   : rim * (1 / (d * d * d) - 1.0f / 27) * (27.0f / 26);
				}
			} else if (kind == TerrainKind::Ramp && z > 1.5f) {
				// Entrada em arco de 1 m, para a frente do corpo não bater no pé da rampa.
				const float g = std::tan(DegreesToRadians(ramp_deg)), d = z - 1.5f;
				h = d < 1.0f ? 0.5f * g * d * d : g * (d - 0.5f);
				h = std::min(h, g * 9.0f);
			}
			t.h[(size_t)iz * t.count + ix] = h;
		}
	}

	auto put = [&](float x, float z, float r, float bury) {
		float h;
		Vec3 n;
		t.Sample(x, z, h, n);
		rocks.push_back({ Vec3(x, h - bury * r, z), r, (uint32_t)rng() });
	};
	if (kind == TerrainKind::Moon) {
		for (int i = 0; i < 260; ++i) {
			const float r = std::min(0.05f * std::pow(uni(0.004f, 1.0f), -1.0f / 2.4f), 0.45f);
			const float x = uni(-half + 1, half - 1), z = uni(-half + 1, half - 1);
			if (std::hypot(x, z) > r + 1.3f) {
				put(x, z, r, uni(0.15f, 0.45f));
			}
		}
	} else if (kind == TerrainKind::Rocks) {
		// Pedras baixas alternadas entre os lados: é onde o rocker-bogie aparece.
		for (int i = 0; i < 12; ++i) {
			const float side = i % 2 ? 0.33f : -0.33f;
			put(side + uni(-0.03f, 0.03f), 1.2f + 0.36f * i, uni(0.085f, 0.11f), 0.10f);
		}
	}
}

/// Pontos de uma pedra irregular em torno da origem, para o fecho convexo.
inline std::vector<JPH::Vec3> RockPoints(const Rock &r) {
	std::mt19937 rng(r.seed);
	auto uni = [&rng](float a, float b) { return a + (b - a) * (rng() / 4294967296.0f); };
	const JPH::Vec3 squash(uni(0.8f, 1.15f), uni(0.6f, 0.85f), uni(0.8f, 1.15f));
	std::vector<JPH::Vec3> pts;
	const int n = 46;
	for (int i = 0; i < n; ++i) {
		const float y = 1 - 2 * (i + 0.5f) / n, a = i * 2.39996f + uni(-0.25f, 0.25f), s = std::sqrt(1 - y * y);
		pts.push_back(r.radius * uni(0.82f, 1.05f) * squash * JPH::Vec3(s * std::cos(a), y, s * std::sin(a)));
	}
	return pts;
}

} // namespace gdjolt

#endif // GDJOLT_LUNAR_TERRAIN_H
