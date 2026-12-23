// Banco de ensaio do rover lunar: solo e montagem de src/, sem Godot.
//
//   rover_probe celula              solo contra a integral de Bekker/Janosi
//   rover_probe parado              peso, carga por roda, afundamento
//   rover_probe rampa  [opções]     maior rampa que sobe (solo)
//   rover_probe degrau [opções]     maior degrau rígido que sobe
//   rover_probe detalhe --faixa=G   uma rampa, segundo a segundo
//   opções: --gravity=1.62 --substeps=8 --speed=0.1 --cell=0.01 --no-diff --faixa=0,30,5 (rampa)
#include <Jolt/Jolt.h>

#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/RegisterTypes.h>

#include "../src/rover_rig.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>

JPH_SUPPRESS_WARNINGS
using namespace JPH;
using namespace gdjolt;

static float gG = 1.62f, gSpeed = 0.1f, gCell = 0.01f;
static int gSub = 8, gFrom = 0, gTo = 30, gStep = 5; // faixa da rampa, em graus
static bool gDiff = true;

struct Sim {
	TempAllocatorImpl temp{ 16 * 1024 * 1024 };
	JobSystemSingleThreaded jobs{ cMaxPhysicsJobs };
	BPLayerInterfaceImpl bpl;
	ObjectVsBroadPhaseLayerFilterImpl ovb;
	ObjectLayerPairFilterImpl ovo;
	PhysicsSystem sys;
	Terrain terrain;
	std::unique_ptr<DeformableSoil> soil;
	Ref<GroupFilterTable> filter;
	RoverParams p;
	RoverParts r;
	WheelContact wc[6];

	/// slope em graus: em vez de inclinar o chão, inclina a gravidade.
	Sim(float slope_deg, float step_h) {
		sys.Init(256, 0, 1024, 1024, bpl, ovb, ovo);
		const float a = DegreesToRadians(slope_deg);
		sys.SetGravity(Vec3(0, -gG * std::cos(a), -gG * std::sin(a)));
		terrain.count = 256;
		terrain.h.assign(256 * 256, 0.0f);
		soil = std::make_unique<DeformableSoil>(&terrain, SoilParams(), gCell);
		filter = MakeRoverGroupFilter(false);
		p.differential = gDiff;
		AddTerrainBody(sys, terrain, filter, p.friction);
		if (step_h > 0.0f) {
			BodyCreationSettings s(new BoxShape(Vec3(3, 0.5f * step_h, 2)), RVec3(0, 0.5f * step_h, 3.0f),
					Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING);
			s.mFriction = p.friction;
			sys.GetBodyInterface().CreateAndAddBody(s, EActivation::DontActivate);
		}
		r = BuildRover(sys, filter, RVec3(0, p.RestHeight(), 0), Quat::sIdentity(), p);
		sys.OptimizeBroadPhase();
	}
	~Sim() { DestroyRover(sys, r); }

	void Run(float secs, float fwd) {
		const float dt = 1.0f / 60.0f / gSub;
		for (int i = 0; i < (int)std::lround(secs * 60); ++i) {
			DriveRover(r, sys.GetBodyInterface(), p, fwd, 0.0f, gSpeed);
			for (int k = 0; k < gSub; ++k) {
				ApplySoil(r, p, *soil, dt, wc);
				sys.Update(dt, 1, &temp, &jobs);
			}
		}
	}
	float Z() const { return (float)r.Chassis()->GetPosition().GetZ(); }
	float RearZ() const { return (float)std::min(r.Wheel(2)->GetPosition().GetZ(), r.Wheel(5)->GetPosition().GetZ()); }
	float Tilt() const {
		return RadiansToDegrees(std::acos(std::min(1.0f, r.Chassis()->GetRotation().RotateAxisY().GetY())));
	}
	float Slip() const {
		float s = 0;
		for (int i = 0; i < 6; ++i) s += RoverWheelSlip(r, p, i) / 6;
		return s;
	}
};

// Roda presa num trilho: afundamento e patinação impostos. O que o solo devolve
// tem que bater com a integral sobre o arco, feita aqui sem usar a grade.
static void CellTest() {
	const SoilParams sp;
	const RoverParams rp;
	const float r = rp.wheel_radius, b = rp.wheel_width, tan_phi = std::tan(DegreesToRadians(sp.phi_deg));
	printf("roda r=%.3f b=%.3f · célula %.0f mm\n", r, b, gCell * 1000);
	printf("  z0 mm  slip |   W grade   W conta   dif |  DP grade  DP conta |  T grade   T conta\n");
	for (float z0 : { 0.004f, 0.008f, 0.016f }) {
		for (float s : { 0.05f, 0.2f, 0.6f }) {
			Terrain t;
			t.count = 64;
			t.h.assign(64 * 64, 0.0f);
			SoilParams q = sp;
			q.damp_normal = q.damp_shear = 0; // a conta não tem amortecimento
			DeformableSoil soil(&t, q, gCell);
			RimShear rim;
			const float v = 0.05f, dt = 1.0f / 480, om = v / (r * (1 - s));
			double W = 0, DP = 0, T = 0;
			int n = 0;
			const int steps = (int)(0.4f / v / dt);
			for (int i = 0; i < steps; ++i) {
				const Quat rot = Quat::sRotation(Vec3::sAxisX(), om * dt * i) * Quat::sRotation(Vec3::sAxisZ(), -0.5f * JPH_PI);
				auto c = soil.Wheel(Vec3(0.003f, r - z0, -0.2f + v * dt * i), rot, Vec3(0, 0, v), Vec3(om, 0, 0), r, b, dt, rim);
				if (i > steps / 2) {
					W += c.force.GetY();
					DP += c.force.GetZ();
					T -= c.torque.GetX();
					++n;
				}
			}
			W /= n, DP /= n, T /= n;
			const double th1 = std::acos(1 - z0 / r), k = sp.k_c / b + sp.k_phi;
			double Wc = 0, DPc = 0, Tc = 0;
			// Atrás do fundo o solo devolve só a parte elástica; o arco vai até
			// onde ela acaba: s = plástico, com plástico = z0 − k·z0/elástico.
			const double zp = z0 - k * z0 / sp.elastic, th2 = -std::acos(std::min(1.0, 1 - zp / r));
			const int N = 20000;
			for (int i = 0; i < N; ++i) {
				const double th = th1 + (th2 - th1) * (i + 0.5) / N, d = (th1 - th2) / N;
				const double sink = r * (std::cos(th) - std::cos(th1));
				const double sg = th >= 0 ? k * sink : std::max(0.0, sp.elastic * (sink - zp));
				const double j = r * ((th1 - th) - (1 - s) * (std::sin(th1) - std::sin(th)));
				const double ta = sg > 0 ? (sp.cohesion + sg * tan_phi) * (1 - std::exp(-j / sp.shear_K)) : 0;
				Wc += b * r * d * (sg * std::cos(th) + ta * std::sin(th));
				DPc += b * r * d * (ta * std::cos(th) - sg * std::sin(th));
				Tc += b * r * r * d * ta;
			}
			printf("  %5.1f  %.2f | %8.3f  %8.3f  %+4.1f%% | %8.3f  %8.3f | %7.4f  %7.4f\n",
					z0 * 1000, s, W, Wc, 100 * (W / Wc - 1), DP, DPc, T, Tc);
		}
	}
}

int main(int argc, char **argv) {
	for (int i = 2; i < argc; ++i) {
		const char *a = argv[i];
		if (!strncmp(a, "--gravity=", 10)) gG = (float)atof(a + 10);
		else if (!strncmp(a, "--speed=", 8)) gSpeed = (float)atof(a + 8);
		else if (!strncmp(a, "--cell=", 7)) gCell = (float)atof(a + 7);
		else if (!strncmp(a, "--substeps=", 11)) gSub = atoi(a + 11);
		else if (!strncmp(a, "--faixa=", 8)) sscanf(a + 8, "%d,%d,%d", &gFrom, &gTo, &gStep);
		else if (!strcmp(a, "--no-diff")) gDiff = false;
		else { fprintf(stderr, "opção desconhecida: %s\n", a); return 1; }
	}
	const char *mode = argc > 1 ? argv[1] : "";
	RegisterDefaultAllocator();
	Factory::sInstance = new Factory();
	RegisterTypes();
	printf("g=%.2f · %d sub-passos · %.2f m/s · célula %.0f mm · diferencial %s\n", gG, gSub, gSpeed, gCell * 1000, gDiff ? "sim" : "NÃO");

	if (!strcmp(mode, "celula")) {
		CellTest();
	} else if (!strcmp(mode, "parado")) {
		Sim s(0, 0);
		s.Run(5, 0);
		float N = 0;
		for (int i = 0; i < 6; ++i) {
			printf("  roda %d  carga %6.2f N  afunda %.2f mm\n", i, s.wc[i].normal_load, 1000 * s.wc[i].sinkage);
			N += s.wc[i].normal_load;
		}
		printf("  soma %.2f N · peso m·g %.2f N (%.1f kg)\n", N, s.p.TotalMass() * gG, s.p.TotalMass());
		printf("  inclinação %.3f° · velocidade %.2e m/s\n", s.Tilt(), s.r.Chassis()->GetLinearVelocity().Length());
		const float z0 = s.Z();
		s.Run(10, 1);
		printf("  10 s andando: %.3f m · patinação %.1f%% · inclinação %.2f°\n", s.Z() - z0, 100 * s.Slip(), s.Tilt());
		for (int i = 0; i < 3; ++i) printf("  roda %d  carga %.2f N  afunda %.2f mm\n", i, s.wc[i].normal_load, 1000 * s.wc[i].sinkage);
	} else if (!strcmp(mode, "rampa")) {
		printf("  rampa | anda em 10 s | patinação | afunda (mm) f/m/t\n");
		for (int d = gFrom; d <= gTo; d += gStep) {
			Sim s((float)d, 0);
			s.Run(3, 0);
			const float z0 = s.Z();
			s.Run(10, 0);
			const float creep = s.Z() - z0;
			s.Run(5, 1);
			const float z1 = s.Z();
			s.Run(10, 1);
			printf("  %4d° | %+7.3f m    | %5.1f%%    | %.1f/%.1f/%.1f · freado escorre %+.4f m\n", d, s.Z() - z1,
					100 * (1 - (s.Z() - z1) / (10 * gSpeed)), 1000 * s.wc[0].sinkage, 1000 * s.wc[1].sinkage, 1000 * s.wc[2].sinkage, creep);
		}
	} else if (!strcmp(mode, "detalhe")) {
		// Uma rampa só, segundo a segundo: a roda gira? com que torque?
		Sim s((float)gFrom, 0);
		s.Run(3, 0);
		for (int i = 0; i < 12; ++i) {
			const float z0 = s.Z();
			s.Run(1, 1);
			printf("  %2d s  anda %+.3f m/s  borda f/m/t %.3f %.3f %.3f m/s  torque %.2f %.2f %.2f N·m  carga %.1f %.1f %.1f  afunda %.1f %.1f %.1f  tração %.2f\n",
					i, s.Z() - z0, RoverWheelSpin(s.r, 0) * 0.085f, RoverWheelSpin(s.r, 1) * 0.085f, RoverWheelSpin(s.r, 2) * 0.085f,
					-s.wc[0].torque.GetX(), -s.wc[1].torque.GetX(), -s.wc[2].torque.GetX(),
					s.wc[0].normal_load, s.wc[1].normal_load, s.wc[2].normal_load,
					1000 * s.wc[0].sinkage, 1000 * s.wc[1].sinkage, 1000 * s.wc[2].sinkage,
					s.wc[0].force.GetZ() + s.wc[1].force.GetZ() + s.wc[2].force.GetZ());
		}
	} else if (!strcmp(mode, "degrau")) {
		for (float h = 0.04f; h < 0.121f; h += 0.02f) {
			Sim s(0, h);
			s.Run(1, 0);
			float tilt = 0, t = 0;
			const float limit = 1.0f + s.p.wheel_radius;
			for (; t < 40 * 0.1f / std::min(gSpeed, 0.1f) && s.RearZ() < limit; t += 0.1f) {
				s.Run(0.1f, 1);
				tilt = std::max(tilt, s.Tilt());
			}
			printf("  degrau %.2f m (%.2f r): %s  %5.1f s · inclinação máx %.1f°\n", h, h / s.p.wheel_radius,
					s.RearZ() >= limit ? "sobe    " : "não sobe", t, tilt);
		}
	} else {
		fprintf(stderr, "uso: rover_probe celula|parado|rampa|degrau [opções]\n");
		return 1;
	}
	return 0;
}
