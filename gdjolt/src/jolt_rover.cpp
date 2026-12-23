#include "jolt_rover.h"

#include <godot_cpp/classes/engine.hpp>
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>

using namespace godot;

#ifdef GDJOLT_HAS_JOLT

#include "jolt_runtime.h"

#include <Jolt/Physics/Collision/Shape/ConvexHullShape.h>

#include <thread>

JPH_SUPPRESS_WARNINGS

using namespace JPH;

namespace gdjolt {

namespace {

Vector3 gd(Vec3Arg v) { return Vector3(v.GetX(), v.GetY(), v.GetZ()); }

/// Transform que leva uma malha, desenhada no referencial do rover em repouso,
/// para onde a peça está.
Transform3D piece(const RoverParts &o, int id) {
	const Body &b = *o.body[id];
	Quat q = b.GetRotation();
	if (id >= RoverParts::kWheel0) {
		// O cilindro nasce deitado; a malha da roda não.
		q = q * Quat::sRotation(Vec3::sAxisZ(), -0.5f * JPH_PI);
	}
	const Vec3 t = Vec3(b.GetPosition()) - q * o.rest[id];
	return Transform3D(Basis(Quaternion(q.GetX(), q.GetY(), q.GetZ(), q.GetW())), gd(t));
}

} // namespace

JoltRover::~JoltRover() {
	if (physics_system) {
		DestroyRover(*physics_system, parts);
		physics_system.reset(); // leva junto o relevo e as pedras
		job_system.reset();
		temp_allocator.reset();
		rock_shapes.clear();
		group_filter = nullptr;
		JoltRelease();
	}
}

void JoltRover::_ready() {
	if (Engine::get_singleton()->is_editor_hint() || physics_system) {
		return;
	}
	JoltAcquire();
	temp_allocator = std::make_unique<TempAllocatorImpl>(16 * 1024 * 1024);
	job_system = std::make_unique<JobSystemThreadPool>(cMaxPhysicsJobs, cMaxPhysicsBarriers,
			(int)std::clamp(std::thread::hardware_concurrency() / 2, 1u, 3u));
	physics_system = std::make_unique<PhysicsSystem>();
	physics_system->Init(1024, 0, 4096, 2048, broad_phase_layer_interface,
			object_vs_broadphase_filter, object_vs_object_filter);
	physics_system->SetGravity(Vec3(0, -(float)gravity, 0));

	MakeTerrain((TerrainKind)terrain_kind, (float)ramp_deg, (uint32_t)terrain_seed, terrain, rocks);
	soil = std::make_unique<DeformableSoil>(&terrain, SoilParams());
	group_filter = MakeRoverGroupFilter(false);
	AddTerrainBody(*physics_system, terrain, group_filter, params.friction);

	BodyInterface &bi = physics_system->GetBodyInterface();
	for (const Rock &r : rocks) {
		const std::vector<Vec3> pts = RockPoints(r);
		RefConst<Shape> shape = ConvexHullShapeSettings(pts.data(), (int)pts.size(), 0.002f).Create().Get();
		rock_shapes.push_back(shape);
		BodyCreationSettings s(shape, RVec3(r.pos), Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING);
		s.mFriction = params.friction;
		bi.CreateAndAddBody(s, EActivation::DontActivate);
	}
	build_rover();
	physics_system->OptimizeBroadPhase();
	push_transforms();
}

void JoltRover::build_rover() {
	// Altura em que nenhuma das seis rodas nasce enterrada.
	float top = -1.0e9f;
	for (int i = 0; i < 6; ++i) {
		float h;
		Vec3 n;
		terrain.Sample(i < 3 ? params.wheel_x : -params.wheel_x, params.wheel_z[i % 3], h, n);
		top = std::max(top, h);
	}
	parts = BuildRover(*physics_system, group_filter, RVec3(0, top + params.RestHeight(), 0), Quat::sIdentity(), params);
}

void JoltRover::respawn() {
	if (physics_system) {
		DestroyRover(*physics_system, parts);
		build_rover();
		push_transforms();
	}
}

void JoltRover::_physics_process(double delta) {
	if (!physics_system) {
		return;
	}
	const float dt = (float)std::min(delta, 1.0 / 30.0) / substeps;
	DriveRover(parts, physics_system->GetBodyInterface(), params, in_forward, in_turn, (float)target_speed);
	for (int i = 0; i < substeps; ++i) {
		ApplySoil(parts, params, *soil, dt, contact);
		physics_system->Update(dt, 1, temp_allocator.get(), job_system.get());
	}
	push_transforms();
}

void JoltRover::push_transforms() {
	static const char *names[] = { "Corpo", nullptr, "Rocker0", "Rocker1", "Bogie0", "Bogie1",
		"Roda0", "Roda1", "Roda2", "Roda3", "Roda4", "Roda5" };
	for (int i = 0; i < RoverParts::kCount; ++i) {
		if (names[i] == nullptr) {
			continue;
		}
		Node3D *n = Object::cast_to<Node3D>(find_child(names[i], false, false));
		if (n != nullptr) {
			n->set_global_transform(piece(parts, i));
		}
	}
}

void JoltRover::set_driver_input(double f, double t) {
	in_forward = (float)f;
	in_turn = (float)t;
}

Transform3D JoltRover::get_rover_transform() const {
	return physics_system ? piece(parts, RoverParts::kChassis) : Transform3D();
}

double JoltRover::get_tilt() const {
	return physics_system ? RadiansToDegrees(std::acos(std::clamp(parts.Chassis()->GetRotation().RotateAxisY().GetY(), -1.0f, 1.0f))) : 0.0;
}
double JoltRover::get_speed() const {
	return physics_system ? parts.Chassis()->GetLinearVelocity().Dot(parts.Chassis()->GetRotation().RotateAxisZ()) : 0.0;
}
double JoltRover::get_rocker_angle(int s) const {
	return physics_system && s >= 0 && s < 2 ? RadiansToDegrees(parts.rocker_hinge[s]->GetCurrentAngle()) : 0.0;
}
double JoltRover::get_bogie_angle(int s) const {
	return physics_system && s >= 0 && s < 2 ? RadiansToDegrees(parts.bogie_hinge[s]->GetCurrentAngle()) : 0.0;
}
double JoltRover::get_wheel_slip(int i) const {
	return physics_system && i >= 0 && i < 6 ? RoverWheelSlip(parts, params, i) : 0.0;
}
double JoltRover::get_wheel_sinkage(int i) const { return i >= 0 && i < 6 ? contact[i].sinkage : 0.0; }
double JoltRover::get_wheel_load(int i) const { return i >= 0 && i < 6 ? contact[i].normal_load : 0.0; }

double JoltRover::get_ground_height(double x, double z) const {
	if (terrain.h.empty()) {
		return 0.0;
	}
	float h;
	Vec3 n;
	terrain.Sample((float)x, (float)z, h, n);
	return h;
}

godot::Array JoltRover::get_terrain_arrays() const {
	const int n = terrain.count;
	PackedVector3Array v, nn;
	PackedInt32Array idx;
	v.resize(n * n);
	nn.resize(n * n);
	idx.resize((n - 1) * (n - 1) * 6);
	Vector3 *pv = v.ptrw(), *pn = nn.ptrw();
	int32_t *pi = idx.ptrw();
	for (int z = 0; z < n; ++z) {
		for (int x = 0; x < n; ++x) {
			pv[z * n + x] = Vector3(terrain.Origin() + x * terrain.cell, terrain.At(x, z), terrain.Origin() + z * terrain.cell);
			const float dx = terrain.At(std::min(x + 1, n - 1), z) - terrain.At(std::max(x - 1, 0), z);
			const float dz = terrain.At(x, std::min(z + 1, n - 1)) - terrain.At(x, std::max(z - 1, 0));
			pn[z * n + x] = Vector3(-dx, 2 * terrain.cell, -dz).normalized();
			if (x < n - 1 && z < n - 1) {
				// Mesma diagonal da física: (0,0)–(1,1). Frente horária, como o Godot quer.
				const int a = z * n + x;
				for (int k : { a, a + 1, a + n + 1, a, a + n + 1, a + n }) {
					*pi++ = k;
				}
			}
		}
	}
	godot::Array out;
	out.resize(Mesh::ARRAY_MAX);
	out[Mesh::ARRAY_VERTEX] = v;
	out[Mesh::ARRAY_NORMAL] = nn;
	out[Mesh::ARRAY_INDEX] = idx;
	return out;
}

godot::Array JoltRover::get_rocks() const {
	godot::Array out;
	for (size_t r = 0; r < rock_shapes.size(); ++r) {
		// A malha é o próprio fecho convexo do colisor: o que se vê é o que bate.
		const auto *hull = static_cast<const ConvexHullShape *>(rock_shapes[r].GetPtr());
		const Vec3 com = hull->GetCenterOfMass();
		PackedVector3Array v, nn;
		for (uint f = 0; f < hull->GetNumFaces(); ++f) {
			uint ids[64];
			const uint c = std::min<uint>(hull->GetFaceVertices(f, 64, ids), 64);
			const Vector3 normal = gd(hull->GetPlanes()[f].GetNormal());
			for (uint k = 2; k < c; ++k) {
				for (uint id : { ids[0], ids[k], ids[k - 1] }) {
					v.push_back(gd(hull->GetPoint(id) + com));
					nn.push_back(normal);
				}
			}
		}
		godot::Array surf;
		surf.resize(Mesh::ARRAY_MAX);
		surf[Mesh::ARRAY_VERTEX] = v;
		surf[Mesh::ARRAY_NORMAL] = nn;
		godot::Array item;
		item.push_back(gd(rocks[r].pos));
		item.push_back(surf);
		out.push_back(item);
	}
	return out;
}

constexpr int kLayer = 256;
constexpr int kSub = kLayer / DeformableSoil::kTile;

int JoltRover::get_rut_layers_per_side() const { return soil ? (soil->TilesPerSide() + kSub - 1) / kSub : 0; }

PackedInt32Array JoltRover::take_dirty_rut_layers() {
	PackedInt32Array out;
	if (!soil) {
		return out;
	}
	const int side = get_rut_layers_per_side(), n = soil->TilesPerSide();
	std::vector<uint8_t> hit((size_t)side * side, 0);
	std::vector<uint8_t> &dirty = soil->Dirty();
	for (int i = 0; i < n * n; ++i) {
		if (dirty[i]) {
			hit[(size_t)(i / n / kSub) * side + i % n / kSub] = 1;
			dirty[i] = 0;
		}
	}
	for (int i = 0; i < side * side; ++i) {
		if (hit[i]) {
			out.push_back(i);
		}
	}
	return out;
}

PackedByteArray JoltRover::get_rut_layer(int layer) const {
	PackedByteArray out;
	out.resize(kLayer * kLayer);
	out.fill(0);
	const int side = get_rut_layers_per_side();
	if (side > 0 && layer >= 0 && layer < side * side) {
		uint8_t *p = out.ptrw();
		const int ox = layer % side * kLayer, oz = layer / side * kLayer;
		for (int z = 0; z < kLayer; ++z) {
			for (int x = 0; x < kLayer; ++x) {
				*p++ = (uint8_t)std::clamp(soil->Rut(ox + x, oz + z) * (255.0f / 0.040f), 0.0f, 255.0f);
			}
		}
	}
	return out;
}

void JoltRover::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_driver_input", "forward", "turn"), &JoltRover::set_driver_input);
	ClassDB::bind_method(D_METHOD("respawn"), &JoltRover::respawn);
	ClassDB::bind_method(D_METHOD("get_rover_transform"), &JoltRover::get_rover_transform);
	ClassDB::bind_method(D_METHOD("get_tilt"), &JoltRover::get_tilt);
	ClassDB::bind_method(D_METHOD("get_speed"), &JoltRover::get_speed);
	ClassDB::bind_method(D_METHOD("get_rocker_angle", "side"), &JoltRover::get_rocker_angle);
	ClassDB::bind_method(D_METHOD("get_bogie_angle", "side"), &JoltRover::get_bogie_angle);
	ClassDB::bind_method(D_METHOD("get_wheel_slip", "wheel"), &JoltRover::get_wheel_slip);
	ClassDB::bind_method(D_METHOD("get_wheel_sinkage", "wheel"), &JoltRover::get_wheel_sinkage);
	ClassDB::bind_method(D_METHOD("get_wheel_load", "wheel"), &JoltRover::get_wheel_load);
	ClassDB::bind_method(D_METHOD("get_mass"), &JoltRover::get_mass);
	ClassDB::bind_method(D_METHOD("get_ground_height", "x", "z"), &JoltRover::get_ground_height);
	ClassDB::bind_method(D_METHOD("get_terrain_arrays"), &JoltRover::get_terrain_arrays);
	ClassDB::bind_method(D_METHOD("get_rocks"), &JoltRover::get_rocks);
	ClassDB::bind_method(D_METHOD("get_rut_layers_per_side"), &JoltRover::get_rut_layers_per_side);
	ClassDB::bind_method(D_METHOD("take_dirty_rut_layers"), &JoltRover::take_dirty_rut_layers);
	ClassDB::bind_method(D_METHOD("get_rut_layer", "layer"), &JoltRover::get_rut_layer);

	// Tudo menos target_speed só vale antes do _ready, que é quando o mundo é montado.
#define PROP(type, name, hint, range)                                                        \
	ClassDB::bind_method(D_METHOD("set_" #name, "v"), &JoltRover::set_##name);               \
	ClassDB::bind_method(D_METHOD("get_" #name), &JoltRover::get_##name);                    \
	ADD_PROPERTY(PropertyInfo(Variant::type, #name, hint, range), "set_" #name, "get_" #name)
	PROP(FLOAT, gravity, PROPERTY_HINT_RANGE, "0,20,0.01");
	PROP(FLOAT, target_speed, PROPERTY_HINT_RANGE, "0.01,1,0.01");
	PROP(INT, substeps, PROPERTY_HINT_RANGE, "1,32,1");
	PROP(INT, terrain, PROPERTY_HINT_ENUM, "Plano,Lua,Rampa,Pedras");
	PROP(FLOAT, ramp_deg, PROPERTY_HINT_RANGE, "0,40,1");
	PROP(INT, terrain_seed, PROPERTY_HINT_NONE, "");
#undef PROP
}

} // namespace gdjolt

#endif // GDJOLT_HAS_JOLT
