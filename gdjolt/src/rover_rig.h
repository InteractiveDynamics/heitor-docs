#ifndef GDJOLT_ROVER_RIG_H
#define GDJOLT_ROVER_RIG_H

// O rover lunar: Pragyan (Chandrayaan-3), rocker-bogie de seis rodas.
//
//   chassi (corpo + painel solar)
//    ├─ Hinge X com curso → rocker (um por lado)
//    │                       ├─ Hinge + motor → roda DIANTEIRA
//    │                       └─ Hinge X com curso → bogie
//    │                                             ├─ Hinge + motor → roda do meio
//    │                                             └─ Hinge + motor → roda traseira
//    └─ Hinge Y → barra diferencial ── haste ── rocker esquerdo
//                                   └─ haste ── rocker direito
//
// 12 corpos, 13 juntas (11 hinges e 2 hastes). Graus de liberdade: 72 − 55 − 2
// = 15 = 6 do rover solto + 6 rodas + 2 bogies + 1 dos rockers.
//
// O bogie é ATRÁS, ao contrário da montagem de rocker_rig.h: é assim no Pragyan.
//
// A barra diferencial obriga os dois rockers a girar em sentidos opostos em
// relação ao corpo, e com isso o corpo fica com a média dos dois. Sem ela o
// corpo, que tem o centro de massa ACIMA dos pivôs, cai até o batente. Em
// rocker_rig.h isso foi contornado pondo o pivô na altura do centro de massa.
//
// Eixos: +z para a frente, +y para cima, +x para a esquerda.

#include <Jolt/Jolt.h>

#include <Jolt/Physics/Collision/Shape/HeightFieldShape.h>
#include <Jolt/Physics/Collision/Shape/OffsetCenterOfMassShape.h>
#include <Jolt/Physics/Collision/Shape/StaticCompoundShape.h>
#include <Jolt/Physics/Constraints/DistanceConstraint.h>

#include "lunar_soil.h"
#include "rocker_rig.h"

namespace gdjolt {

struct RoverParams {
	// Publicado: massa 26 kg (ISRO); 680 mm entre os eixos da frente e de trás e
	// 750 mm entre as faces de fora das rodas (Iyer et al., Current Science 128, 2025).
	// Roda de ~170 mm: RoverDevKit (rovers.yaml), que cita material da ISRO.
	float wheel_radius = 0.085f;
	// Do modelo 3D (OmniLRS), depois de levado às medidas publicadas.
	float wheel_width = 0.069f;
	float wheel_x = 0.340f;
	float wheel_y = -0.156f;
	float wheel_z[3] = { 0.3532f, -0.0127f, -0.3268f }; // frente, meio, trás
	float rocker_pivot[3] = { 0.217f, 0.048f, 0.017f };
	float bogie_pivot[3] = { 0.2466f, -0.058f, -0.163f };
	// Divisão dos 26 kg: estimativa do OmniLRS. 0,3 kg da barra saem do corpo.
	float body_mass = 16.7f, bar_mass = 0.3f, panel_mass = 1.5f;
	float rocker_mass = 0.9f, bogie_mass = 0.6f, wheel_mass = 0.75f;
	// Cursos: também estimativa do OmniLRS.
	float rocker_limit_deg = 25.0f, bogie_limit_deg = 35.0f;
	// Sem fonte publicada; 10 N·m é a estimativa do OmniLRS. Folgado de propósito,
	// para a tração e não o motor ser o limite. Com 3 N·m a roda de trás, que leva
	// o dobro da carga na subida, travava a 14° na gravidade da Terra.
	float motor_torque = 10.0f;
	// Metal contra rocha. Sem fonte; só vale nas pedras e no degrau rígido.
	float friction = 0.6f;
	bool differential = true;
	Grouser grouser; ///< garras das rodas; o padrão é roda lisa
	// Só o explorador de projeto (tools/explorador) mexe nestes dois. A escala
	// multiplica as medidas em z de rodas, pivôs e caixas; o desvio sobe (+) ou
	// desce (−) o centro de massa do chassi sem mudar as caixas de colisão.
	float length_scale = 1.0f;
	float chassis_com_dy = 0.0f;

	float TotalMass() const {
		return body_mass + bar_mass + panel_mass + 2 * (rocker_mass + bogie_mass) + 6 * wheel_mass;
	}
	/// Altura da origem com as rodas encostando num chão plano em y = 0.
	float RestHeight() const { return wheel_radius - wheel_y; }
};

struct RoverParts {
	enum { kChassis, kBar, kRocker0, kRocker1, kBogie0, kBogie1, kWheel0, kCount = 12 };
	JPH::Body *body[kCount] = {};
	JPH::Vec3 rest[kCount]; ///< posição de cada corpo no referencial do rover
	JPH::Ref<JPH::HingeConstraint> rocker_hinge[2], bogie_hinge[2], wheel_hinge[6], bar_hinge;
	JPH::Ref<JPH::DistanceConstraint> rod[2];
	RimShear rim[6]; ///< memória de cisalhamento de cada roda

	JPH::Body *Chassis() const { return body[kChassis]; }
	/// Rodas 0..2 à esquerda (frente, meio, trás), 3..5 à direita.
	JPH::Body *Wheel(int i) const { return body[kWheel0 + i]; }
};

/// Subgrupo do terreno rígido. As rodas o ignoram: quem as segura é o solo.
constexpr int kRoverTerrainSubGroup = RoverParts::kCount;

inline JPH::Ref<JPH::GroupFilterTable> MakeRoverGroupFilter(bool wheels_hit_terrain) {
	JPH::Ref<JPH::GroupFilterTable> f = MakeRockerGroupFilter(RoverParts::kCount + 1);
	for (int i = 0; i < RoverParts::kCount; ++i) {
		if (i < RoverParts::kWheel0 || wheels_hit_terrain) {
			f->EnableCollision(i, kRoverTerrainSubGroup);
		}
	}
	return f;
}

inline RoverParts BuildRover(JPH::PhysicsSystem &sys, JPH::GroupFilterTable *filter,
		JPH::RVec3Arg origin, JPH::QuatArg rot, const RoverParams &p) {
	using namespace JPH;
	BodyInterface &bi = sys.GetBodyInterface();
	RoverParts o;

	auto add = [&](int id, const Shape *shape, Vec3 at, QuatArg local, float mass, float mu) {
		o.rest[id] = at;
		o.body[id] = detail::MakeRockerBody(bi, shape, origin + rot * at, rot * local, mass, mu, filter, id);
	};
	auto hinge = [&](int a, int b, Vec3 at, Vec3 axis, Vec3 normal, float limit_deg, float torque) {
		HingeConstraintSettings s;
		s.mPoint1 = s.mPoint2 = origin + rot * at;
		s.mHingeAxis1 = s.mHingeAxis2 = rot * axis;
		s.mNormalAxis1 = s.mNormalAxis2 = rot * normal;
		if (limit_deg > 0.0f) {
			s.mLimitsMin = -DegreesToRadians(limit_deg);
			s.mLimitsMax = DegreesToRadians(limit_deg);
		}
		if (torque > 0.0f) {
			s.mMotorSettings = MotorSettings(2.0f, 1.0f, 0.0f, torque);
		}
		auto *c = static_cast<HingeConstraint *>(s.Create(*o.body[a], *o.body[b]));
		sys.AddConstraint(c);
		return c;
	};
	const float ls = p.length_scale;
	const Vec3 X = Vec3::sAxisX(), Y = Vec3::sAxisY(), Z = Vec3::sAxisZ();

	// Corpo e painel num corpo só, cada caixa com a sua densidade: o centro de
	// massa e a inércia saem da soma, inclusive o desvio lateral do painel.
	{
		const Vec3 hb(0.226f, 0.084f, 0.369f * ls), hp(0.02f, 0.29f, 0.27f * ls);
		Ref<BoxShape> body = new BoxShape(hb, 0.01f), panel = new BoxShape(hp, 0.01f);
		body->SetDensity(p.body_mass / body->GetVolume());
		panel->SetDensity(p.panel_mass / panel->GetVolume());
		StaticCompoundShapeSettings s;
		// Medidas das caixas: as da malha (tools/prep_rover.py).
		s.AddShape(Vec3(0, -0.008f, 0.013f * ls), Quat::sIdentity(), body);
		s.AddShape(Vec3(0.223f, 0.37f, -0.044f * ls), Quat::sIdentity(), panel);
		RefConst<Shape> shape = s.Create().Get();
		if (p.chassis_com_dy != 0.0f) {
			shape = new OffsetCenterOfMassShape(shape, Vec3(0, p.chassis_com_dy, 0));
		}
		add(RoverParts::kChassis, shape, Vec3::sZero(), Quat::sIdentity(), p.body_mass + p.panel_mass, p.friction);
	}

	const Vec3 rp(p.rocker_pivot[0], p.rocker_pivot[1], p.rocker_pivot[2] * ls);
	const Vec3 bp(p.bogie_pivot[0], p.bogie_pivot[1], p.bogie_pivot[2] * ls);
	const auto mirror = [](Vec3 v, int side) { return side == 0 ? v : Vec3(-v.GetX(), v.GetY(), v.GetZ()); };

	// Barra diferencial: 7 cm acima dos pivôs, 10 cm atrás deles.
	const float lever = 0.07f, rod_len = 0.10f;
	const Vec3 bar_at(0, rp.GetY() + lever, rp.GetZ() - rod_len);
	if (p.differential) {
		add(RoverParts::kBar, new BoxShape(Vec3(rp.GetX(), 0.01f, 0.01f), 0.002f), bar_at,
				Quat::sIdentity(), p.bar_mass, p.friction);
		o.bar_hinge = hinge(RoverParts::kChassis, RoverParts::kBar, bar_at, Y, Z, 30.0f, 0.0f);
	}

	RefConst<Shape> rocker_shape = new BoxShape(Vec3(0.015f, 0.02f, 0.26f * ls), 0.005f);
	RefConst<Shape> bogie_shape = new BoxShape(Vec3(0.015f, 0.02f, 0.15f * ls), 0.005f);
	RefConst<Shape> wheel_shape = new CylinderShape(0.5f * p.wheel_width, p.wheel_radius, 0.005f);
	const Quat lay = Quat::sRotation(Z, 0.5f * JPH_PI);

	for (int side = 0; side < 2; ++side) {
		const int rk = RoverParts::kRocker0 + side, bg = RoverParts::kBogie0 + side;
		add(rk, rocker_shape, mirror(Vec3(0.25f, -0.02f, 0.10f * ls), side), Quat::sIdentity(), p.rocker_mass, p.friction);
		add(bg, bogie_shape, mirror(Vec3(0.25f, -0.10f, -0.17f * ls), side), Quat::sIdentity(), p.bogie_mass, p.friction);
		o.rocker_hinge[side] = hinge(RoverParts::kChassis, rk, mirror(rp, side), X, Z, p.rocker_limit_deg, 0.0f);
		o.bogie_hinge[side] = hinge(rk, bg, mirror(bp, side), X, Z, p.bogie_limit_deg, 0.0f);
		for (int k = 0; k < 3; ++k) {
			const int w = side * 3 + k;
			const Vec3 at = mirror(Vec3(p.wheel_x, p.wheel_y, p.wheel_z[k] * ls), side);
			add(RoverParts::kWheel0 + w, wheel_shape, at, lay, p.wheel_mass, p.friction);
			o.wheel_hinge[w] = hinge(k == 0 ? rk : bg, RoverParts::kWheel0 + w, at, X, Z, 0.0f, p.motor_torque);
		}
		if (p.differential) {
			DistanceConstraintSettings s; // haste sem massa
			s.mPoint1 = origin + rot * mirror(rp + Vec3(0, lever, 0), side);
			s.mPoint2 = origin + rot * mirror(Vec3(rp.GetX(), bar_at.GetY(), bar_at.GetZ()), side);
			o.rod[side] = static_cast<DistanceConstraint *>(s.Create(*o.body[rk], *o.body[RoverParts::kBar]));
			sys.AddConstraint(o.rod[side]);
		}
	}
	return o;
}

inline float RoverWheelSpin(const RoverParts &o, int i) {
	const JPH::Body &a = *o.wheel_hinge[i]->GetBody1(), &b = *o.wheel_hinge[i]->GetBody2();
	return (b.GetAngularVelocity() - a.GetAngularVelocity()).Dot(a.GetRotation() * JPH::Vec3::sAxisX());
}

/// Patinação da roda, 1 − v/(ω·r). Parada devolve 0.
inline float RoverWheelSlip(const RoverParts &o, const RoverParams &p, int i) {
	const float rim = RoverWheelSpin(o, i) * p.wheel_radius;
	if (std::abs(rim) < 0.002f) {
		return 0.0f;
	}
	const JPH::Vec3 fwd = o.wheel_hinge[i]->GetBody1()->GetRotation() * JPH::Vec3::sAxisZ();
	return std::clamp(1.0f - o.Wheel(i)->GetLinearVelocity().Dot(fwd) / rim, -1.0f, 1.0f);
}

/// `forward` e `turn` em [-1, 1]. Sem direção nas rodas: curva por diferença de
/// velocidade entre os lados, como no Pragyan. Parado, o motor segura a roda.
inline void DriveRover(RoverParts &o, JPH::BodyInterface &bi, const RoverParams &p,
		float forward, float turn, float speed) {
	for (int i = 0; i < 6; ++i) {
		const float side = std::clamp(forward + (i < 3 ? turn : -turn), -1.0f, 1.0f);
		o.wheel_hinge[i]->SetMotorState(JPH::EMotorState::Velocity);
		o.wheel_hinge[i]->SetTargetAngularVelocity(side * speed / p.wheel_radius);
	}
	for (JPH::Body *b : o.body) {
		if (b != nullptr) {
			bi.ActivateBody(b->GetID());
		}
	}
}

/// Aplica o solo às seis rodas. Uma vez por sub-passo, antes do Update.
inline void ApplySoil(RoverParts &o, const RoverParams &p, DeformableSoil &soil, float dt, WheelContact out[6]) {
	for (int i = 0; i < 6; ++i) {
		JPH::Body &w = *o.Wheel(i);
		out[i] = soil.Wheel(JPH::Vec3(w.GetCenterOfMassPosition()), w.GetRotation(), w.GetLinearVelocity(),
				w.GetAngularVelocity(), p.wheel_radius, p.wheel_width, dt, o.rim[i], p.grouser);
		w.AddForce(out[i].force);
		w.AddTorque(out[i].torque);
	}
}

inline void DestroyRover(JPH::PhysicsSystem &sys, RoverParts &o) {
	auto drop = [&sys](auto &c) {
		if (c != nullptr) {
			sys.RemoveConstraint(c);
			c = nullptr;
		}
	};
	for (auto &c : o.rod) drop(c);
	for (auto &c : o.wheel_hinge) drop(c);
	for (auto &c : o.bogie_hinge) drop(c);
	for (auto &c : o.rocker_hinge) drop(c);
	drop(o.bar_hinge);
	for (JPH::Body *&b : o.body) {
		if (b != nullptr) {
			sys.GetBodyInterface().RemoveBody(b->GetID());
			sys.GetBodyInterface().DestroyBody(b->GetID());
			b = nullptr;
		}
	}
}

/// Corpo estático do relevo, no subgrupo que as rodas ignoram.
inline JPH::Body *AddTerrainBody(JPH::PhysicsSystem &sys, const Terrain &t, JPH::GroupFilterTable *filter, float friction) {
	using namespace JPH;
	HeightFieldShapeSettings hs(t.h.data(), Vec3(t.Origin(), 0, t.Origin()), Vec3(t.cell, 1, t.cell), t.count);
	hs.mBitsPerSample = 16;
	BodyCreationSettings b(hs.Create().Get(), RVec3::sZero(), Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING);
	b.mFriction = friction;
	b.mCollisionGroup = CollisionGroup(filter, 0, kRoverTerrainSubGroup);
	Body *body = sys.GetBodyInterface().CreateBody(b);
	sys.GetBodyInterface().AddBody(body->GetID(), EActivation::DontActivate);
	return body;
}

} // namespace gdjolt

#endif // GDJOLT_ROVER_RIG_H
