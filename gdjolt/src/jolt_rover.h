#ifndef GDJOLT_JOLT_ROVER_H
#define GDJOLT_JOLT_ROVER_H

#include <godot_cpp/classes/node3d.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>

#ifdef GDJOLT_HAS_JOLT

#include <Jolt/Jolt.h>

#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/PhysicsSystem.h>

#include "jolt_layers.h"
#include "lunar_terrain.h"
#include "rover_rig.h"

#include <memory>

namespace gdjolt {

// O rover lunar no Godot: a montagem de rover_rig.h sobre o solo deformável de
// lunar_soil.h, os mesmos headers do banco (tools/rover_probe.cpp).
//
// Filhos Node3D chamados Corpo, Rocker0/1, Bogie0/1 e Roda0..5 seguem as peças.
// As malhas ficam todas no referencial do rover em repouso.
class JoltRover : public godot::Node3D {
	GDCLASS(JoltRover, godot::Node3D)

public:
	~JoltRover() override;

	void _ready() override;
	void _physics_process(double delta) override;

	void set_driver_input(double forward, double turn);
	void respawn(); ///< de volta à origem; os sulcos ficam

	/// Cada corpo em relação ao mundo já descontado o repouso: onde pôr a malha.
	godot::Transform3D get_rover_transform() const;
	double get_tilt() const;
	double get_speed() const; ///< m/s, para a frente do corpo
	double get_rocker_angle(int side) const;
	double get_bogie_angle(int side) const;
	double get_wheel_slip(int wheel) const;
	double get_wheel_sinkage(int wheel) const;
	double get_wheel_load(int wheel) const;
	double get_mass() const { return params.TotalMass(); }
	double get_ground_height(double x, double z) const;

	/// Malha do relevo, no formato de ArrayMesh.add_surface_from_arrays.
	godot::Array get_terrain_arrays() const;
	/// Uma entrada por pedra: [Vector3 posição, Array de superfície].
	godot::Array get_rocks() const;

	/// Sulcos para a textura: blocos de 256 × 256 células de 1 cm, um byte por
	/// célula, 255 = 40 mm. take_dirty_rut_layers devolve os que mudaram.
	int get_rut_layers_per_side() const;
	godot::PackedInt32Array take_dirty_rut_layers();
	godot::PackedByteArray get_rut_layer(int layer) const;

	void set_gravity(double v) { gravity = v < 0.0 ? 0.0 : v; }
	double get_gravity() const { return gravity; }
	void set_target_speed(double v) { target_speed = v; }
	double get_target_speed() const { return target_speed; }
	void set_substeps(int v) { substeps = v < 1 ? 1 : v; }
	int get_substeps() const { return substeps; }
	void set_terrain(int v) { terrain_kind = v; }
	int get_terrain() const { return terrain_kind; }
	void set_ramp_deg(double v) { ramp_deg = v; }
	double get_ramp_deg() const { return ramp_deg; }
	void set_terrain_seed(int v) { terrain_seed = v; }
	int get_terrain_seed() const { return terrain_seed; }

protected:
	static void _bind_methods();

private:
	void build_rover();
	void push_transforms();

	std::unique_ptr<JPH::TempAllocatorImpl> temp_allocator;
	std::unique_ptr<JPH::JobSystemThreadPool> job_system;
	BPLayerInterfaceImpl broad_phase_layer_interface;
	ObjectVsBroadPhaseLayerFilterImpl object_vs_broadphase_filter;
	ObjectLayerPairFilterImpl object_vs_object_filter;
	std::unique_ptr<JPH::PhysicsSystem> physics_system;

	Terrain terrain;
	std::vector<Rock> rocks;
	std::vector<JPH::RefConst<JPH::Shape>> rock_shapes;
	std::unique_ptr<DeformableSoil> soil;
	JPH::Ref<JPH::GroupFilterTable> group_filter;
	RoverParams params;
	RoverParts parts;
	WheelContact contact[6];

	// Lua por padrão. 8 sub-passos: o solo é rígido para rodas de 0,75 kg.
	double gravity = 1.62;
	double target_speed = 0.2;
	double ramp_deg = 15.0;
	int substeps = 8;
	int terrain_kind = 1;
	int terrain_seed = 7;
	float in_forward = 0.0f, in_turn = 0.0f;
};

} // namespace gdjolt

#else

namespace gdjolt {

class JoltRover : public godot::Node3D {
	GDCLASS(JoltRover, godot::Node3D)

protected:
	static void _bind_methods() {}
};

} // namespace gdjolt

#endif // GDJOLT_HAS_JOLT

#endif // GDJOLT_JOLT_ROVER_H
