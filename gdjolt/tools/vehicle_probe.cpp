// Banco de ensaio · Jolt puro, sem o Godot no caminho.
//
// Monta DUAS plataformas diferentes e submete as duas à MESMA manobra — acelerar
// em reta contra um degrau — para responder a pergunta que decide o rumo do
// projeto: a articulação de verdade segura o chassi mais nivelado que o modelo
// de um corpo só?
//
//   --rig=lumped   VehicleConstraint de quatro rodas · UM corpo rígido, sem
//                  articulação nenhuma. Boa modelagem de pneu (curvas de slip,
//                  clamp μ·N), zero mecanismo.
//
//   --rig=rocker   chassi + dois braços articulados + quatro rodas, ligados por
//                  HingeConstraint. Sete corpos, seis juntas. As rodas são
//                  acionadas pelo EIXO, com motor na junta, como na vida real.
//                  Mecanismo de verdade; o pneu vira atrito comum de corpo
//                  rígido.
//
//   --rig=bogie    rocker-bogie de seis rodas: o rocker segura a roda traseira
//                  e, na frente, um bogie articulado com duas rodas. Onze
//                  corpos, dez juntas. Mesmo entre-eixos, bitola e massa do
//                  rocker de quatro — muda só o mecanismo.
//
//   --rig=carro    o carro com rodas de verdade: chassi + quatro rodas que são
//                  corpos, presas por SixDOFConstraint com mola no curso
//                  vertical. Cinco corpos, quatro juntas. É o lumped com as
//                  rodas promovidas a corpo (src/car_rig.h).
//
//   --rig=buggy    o carro com as medidas do modelo 3D Buggy_2 (BuggyParams em
//                  src/car_rig.h): mesma massa, mola e motor, roda e chassi
//                  do buggy. Entra no --rig=all como quinta linha (as
//                  quatro de referência não mudam), no --sweep e no --testers.
//
//   --rig=all      as quatro, uma depois da outra ("both" continua sendo lumped
//                  e rocker, como na primeira versão do ensaio).
//
//   --testers      compara os três testadores de colisão da VehicleConstraint
//                  (raio, esfera, cilindro) contra as montagens articuladas,
//                  medindo quanto a roda atravessa a face do degrau e o "pulo"
//                  da roda dianteira.
//
//   --tester=X     raio | esfera | cilindro: o testador do lumped fora do
//                  --testers (ex.: --rig=lumped --tester=cilindro --steps=720).
//
//   --susp-lift=X  sobe o ponto de onde o testador varre, mantendo a roda, a
//   --susp-min=X   mola e o curso no lugar; encurta o batente de compressão.
//                  Só no lumped. Serviram para mostrar que o cilindro para em
//                  0,40 m por causa da face do degrau, não da suspensão.
//
//   --sweep        varre o degrau de 0,10 a 0,50 m nas quatro montagens e
//                  imprime só a tabela de quem sobe o quê.
//
//   --friction=X   atrito do chão e das rodas-corpo (rocker, bogie, carro).
//                  Acima do raio da roda, quem sobe é quem escala a face por
//                  atrito; este botão mostra o quanto o limite depende dele.
//
//   --forces=ARQ   grava as forças em cada eixo, sub-passo a sub-passo (CSV):
//                  contato na quina e no piso, junta, mola, motor, aceleração
//                  do centro de massa e o resíduo do balanço. Só com
//                  --rig=carro ou --rig=buggy.
//
//   --edge-radius=R  raio da quina do degrau (m). O padrão do Jolt é 0,05: a
//                  caixa nasce com a aresta arredondada. 0 = quina viva.
//
//   --slop=S       folga de penetração do solver (m); o padrão do Jolt é 0,02.
//
//   --no-contact-cache  refaz o contato em todo sub-passo. Por padrão o Jolt o
//                  reaproveita até a roda girar 2°, com a normal presa à roda:
//                  ela gira junto e a quina parece mais deitada do que é.
//
//   --threads=N    threads extras do Jolt. 0 = só a principal: o resultado é o
//                  mesmo e a varredura sai mais rápida. O µs/quadro muda, então
//                  não use para medir custo.
//
//   --spring-hz=F  frequência da mola do carro e do buggy, com o alvo deslocado
//                  para o carro parado ficar na mesma altura.
//
// A métrica principal é a INCLINAÇÃO DO CHASSI durante a passagem pelo degrau.
// É ela que diz se o mecanismo está fazendo o que o rocker-bogie existe para
// fazer: deixar uma roda subir sem levar o chassi junto.
//
// O cronômetro em volta do Update também mede o custo por passo — é a
// instrumentação que a faixa A do roadmap vai precisar.
//
// Baseado em HelloWorld/HelloWorld.cpp, Samples/Tests/Vehicle/
// VehicleConstraintTest.cpp e VehicleSixDOFTest.cpp do repositório do Jolt.

#include <Jolt/Jolt.h>

#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Collision/GroupFilterTable.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CylinderShape.h>
#include <Jolt/Physics/Collision/Shape/OffsetCenterOfMassShape.h>
#include <Jolt/Physics/Constraints/HingeConstraint.h>
#include <Jolt/Physics/PhysicsSettings.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/Physics/Vehicle/VehicleCollisionTester.h>
#include <Jolt/Physics/Vehicle/VehicleConstraint.h>
#include <Jolt/Physics/Vehicle/WheeledVehicleController.h>
#include <Jolt/RegisterTypes.h>

#include "../src/car_rig.h"
#include "../src/jolt_layers.h"
#include "../src/rocker_rig.h"
#include "contact_impulses.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <memory>
#include <thread>
#include <vector>

JPH_SUPPRESS_WARNINGS

using namespace JPH;
using namespace JPH::literals;
using namespace gdjolt;

// ---------------------------------------------------------------------------
// infraestrutura
// ---------------------------------------------------------------------------

static void TraceImpl(const char *inFMT, ...) {
	va_list list;
	va_start(list, inFMT);
	char buffer[1024];
	vsnprintf(buffer, sizeof(buffer), inFMT, list);
	va_end(list);
	std::cout << buffer << std::endl;
}

#ifdef JPH_ENABLE_ASSERTS
static bool AssertFailedImpl(const char *inExpression, const char *inMessage, const char *inFile, uint inLine) {
	std::cout << inFile << ":" << inLine << ": (" << inExpression << ") "
			  << (inMessage != nullptr ? inMessage : "") << std::endl;
	return true;
}
#endif

// ---------------------------------------------------------------------------
// parâmetros comuns às duas plataformas
//
// Mesma pegada no chão, mesma massa total, mesmo raio de roda. Sem isso a
// comparação não vale nada: qualquer diferença de inclinação poderia ser
// geometria em vez de mecanismo.
// ---------------------------------------------------------------------------

static constexpr float kWheelRadius = 0.3f;
static constexpr float kWheelWidth = 0.2f;
static constexpr float kHalfLength = 2.0f; // meia distância entre eixos + folga
static constexpr float kHalfWidth = 0.9f;  // meia bitola
static constexpr float kHalfHeight = 0.2f;
static constexpr float kTotalMass = 1500.0f;

// Onde as rodas ficam, em Z, nas duas plataformas.
static constexpr float kAxleZ = kHalfLength - 2.0f * kWheelRadius; // 1.4

// O atrito PADRÃO de corpo no Jolt é 0.2 (BodyCreationSettings.h:107) — baixo
// demais: a roda acionada por motor patina em vez de subir o degrau. Este valor
// é parâmetro do experimento, não detalhe.
static float gFriction = 1.0f; // --friction
// --car-box=C,L: caixa do colisor do carro e do buggy (comprimento e largura
// totais, m). 0 = herda das rodas, como sempre.
static float gCarBoxLength = 0.0f;
static float gCarBoxWidth = 0.0f;
// --box-lift=H: sobe a caixa do chassi do rocker e do bogie (m), CM no lugar.
static float gBoxLift = 0.0f;
// --car-radius / --car-axle / --car-track: troca UMA medida do carro (raio,
// meio entre-eixos, meia bitola, m) para separar o efeito de cada uma. 0 = não.
static float gCarRadius = 0.0f;
static float gCarAxle = 0.0f;
static float gCarTrack = 0.0f;
static constexpr float kWheelFriction = 1.0f;
// --gravity=G: aceleração da gravidade (m/s²). Terra 9,81 · Lua 1,62.
static float gGravity = 9.81f;
// --motor-torque=T e --motor-free=V: motor DC do rocker, do bogie, do carro e
// do buggy. T = torque com a roda parada (N·m por roda), V = velocidade da
// borda da roda em que o torque chega a zero (m/s). Sem --motor-free o torque
// é constante, como sempre foi. O lumped não muda: o motor dele é outro.
static float gMotorTorque = 0.0f;
static float gMotorFree = 0.0f;
// --edge-radius, --slop, --spring-hz: -1 = não mexe, fica o padrão.
static float gEdgeRadius = -1.0f;
static float gSlop = -1.0f;
static float gSpringHz = -1.0f;
static bool gContactCache = true; // --no-contact-cache
static const char *gForcesPath = nullptr; // --forces
static int gThreads = -1; // --threads: -1 = todos os núcleos menos um

// A manobra padrão.
static constexpr float kDeltaTime = 1.0f / 60.0f;
// Velocidade-alvo em m/s, IGUAL para as duas plataformas. Sem isto o ensaio
// compara um carro a 19 m/s com um rover a 1,8 m/s, e qualquer diferença de
// inclinação vira artefato da velocidade em vez de resultado do mecanismo.
static float kTargetSpeed = 1.5f; // --speed: devagar aproxima a conta quasi-estática
static constexpr int kSettleSteps = 60;    // 1 s parado, para assentar
static constexpr float kSpawnHeight = 0.75f;

struct World {
	PhysicsSystem *system = nullptr;
	BodyInterface *bi = nullptr;
	Ref<GroupFilterTable> group_filter;
};

// ---------------------------------------------------------------------------
// a interface que as duas plataformas implementam
// ---------------------------------------------------------------------------

class Rig {
public:
	virtual ~Rig() = default;

	virtual const char *Name() const = 0;
	virtual void Build(World &w, RVec3Arg origin) = 0;
	virtual void Drive(World &w, bool go) = 0;
	virtual const Body *Chassis() const = 0;

	/// Centro da roda dianteira (lado 0), em coordenadas do mundo. É onde se
	/// mede se a roda atravessa a face do degrau.
	virtual RVec3 FrontWheelCenter() const = 0;

	/// Raio da roda e meio entre-eixos, para a penetração e o critério "subiu".
	/// Lumped, rocker, bogie e carro usam as mesmas medidas; o buggy, as dele.
	virtual float WheelRadius() const { return kWheelRadius; }
	virtual float AxleZ() const { return kAxleZ; }

	/// Patinação média das rodas neste passo (0 = rola, 1 = gira parado);
	/// -1 = nenhuma roda girando ou a montagem não mede (lumped).
	virtual float Slip() const { return -1.0f; }

	/// Corpos e juntas do carro, para o --forces. nullptr = montagem sem suporte.
	virtual const CarParts *Car() const { return nullptr; }

	/// Uma linha de telemetria específica da plataforma (ângulos das juntas,
	/// comprimento da suspensão...). Vazio é aceitável.
	virtual void DetailRow(char *out, size_t n) const { out[0] = '\0'; (void)n; }
	virtual const char *DetailHeader() const { return ""; }

	/// Inclinação do chassi em relação à vertical do mundo, em graus.
	/// É a métrica principal do experimento.
	float TiltDegrees() const {
		Vec3 up = Chassis()->GetRotation().RotateAxisY();
		float c = std::min(1.0f, std::max(-1.0f, up.Dot(Vec3::sAxisY())));
		return RadiansToDegrees(std::acos(c));
	}
};

// ---------------------------------------------------------------------------
// plataforma A · lumped — a VehicleConstraint que já existia
// ---------------------------------------------------------------------------

// Geometria da suspensão do lumped, ajustável para o experimento do limite do
// cilindro (--susp-lift, --susp-min). O padrão é o de sempre.
//
// O testador de colisão varre a partir do ponto de fixação (mPosition), não da
// roda. --susp-lift sobe esse ponto e alonga os dois comprimentos na mesma
// medida: a roda, o curso e a mola ficam onde estavam, só a varredura começa
// mais alto. --susp-min encurta o batente de compressão: mais curso para a roda
// subir em relação ao chassi.
static float gSuspLift = 0.0f;
static float gSuspMin = 0.3f;

static WheelSettingsWV *MakeWheelWV(Vec3Arg position, float max_steer, float hand_brake) {
	WheelSettingsWV *w = new WheelSettingsWV;
	w->mPosition = position + Vec3(0, gSuspLift, 0);
	w->mRadius = kWheelRadius;
	w->mWidth = kWheelWidth;
	w->mSuspensionMinLength = gSuspMin + gSuspLift;
	w->mSuspensionMaxLength = 0.5f + gSuspLift;
	w->mSuspensionSpring.mFrequency = 1.5f;
	w->mSuspensionSpring.mDamping = 0.5f;
	w->mMaxSteerAngle = max_steer;
	w->mMaxHandBrakeTorque = hand_brake;
	return w;
}

/// Como a VehicleConstraint procura o chão embaixo de cada roda.
enum class Tester { Ray, Sphere, Cylinder };

static const char *TesterName(Tester t) {
	switch (t) {
		case Tester::Sphere: return "esfera";
		case Tester::Cylinder: return "cilindro";
		default: return "raio";
	}
}

class LumpedRig final : public Rig {
public:
	explicit LumpedRig(Tester tester = Tester::Ray) : mTester(tester) {}

	const char *Name() const override { return "lumped"; }
	const Body *Chassis() const override { return mBody; }

	RVec3 FrontWheelCenter() const override {
		// A roda não é corpo: a posição vem da constraint (roda 0 = dianteira).
		return mConstraint->GetWheelWorldTransform(0, Vec3::sAxisX(), Vec3::sAxisY()).GetTranslation();
	}

	void Build(World &w, RVec3Arg origin) override {
		// Um corpo rígido SÓ. As rodas não são corpos: são dados na constraint.
		RefConst<Shape> shape = OffsetCenterOfMassShapeSettings(
				Vec3(0, -kHalfHeight, 0),
				new BoxShape(Vec3(kHalfWidth, kHalfHeight, kHalfLength)))
									.Create()
									.Get();

		BodyCreationSettings bcs(shape, origin, Quat::sIdentity(),
				EMotionType::Dynamic, Layers::MOVING);
		bcs.mOverrideMassProperties = EOverrideMassProperties::CalculateInertia;
		bcs.mMassPropertiesOverride.mMass = kTotalMass;
		bcs.mFriction = kWheelFriction;

		mBody = w.bi->CreateBody(bcs);
		w.bi->AddBody(mBody->GetID(), EActivation::Activate);

		VehicleConstraintSettings v;
		const float wy = -0.9f * kHalfHeight;
		v.mWheels = {
			MakeWheelWV(Vec3(kHalfWidth, wy, kAxleZ), 0.0f, 0.0f),
			MakeWheelWV(Vec3(-kHalfWidth, wy, kAxleZ), 0.0f, 0.0f),
			MakeWheelWV(Vec3(kHalfWidth, wy, -kAxleZ), 0.0f, 0.0f),
			MakeWheelWV(Vec3(-kHalfWidth, wy, -kAxleZ), 0.0f, 0.0f),
		};

		// Tração nas quatro, para ser comparável com o rocker (que também tem
		// motor nas quatro).
		WheeledVehicleControllerSettings *ctrl = new WheeledVehicleControllerSettings;
		ctrl->mDifferentials.resize(2);
		ctrl->mDifferentials[0].mLeftWheel = 0;
		ctrl->mDifferentials[0].mRightWheel = 1;
		ctrl->mDifferentials[1].mLeftWheel = 2;
		ctrl->mDifferentials[1].mRightWheel = 3;
		ctrl->mDifferentials[0].mEngineTorqueRatio = 0.5f;
		ctrl->mDifferentials[1].mEngineTorqueRatio = 0.5f;
		v.mController = ctrl;

		mConstraint = new VehicleConstraint(*mBody, v);
		// O raio enxerga um ponto só embaixo da roda. A esfera e o cilindro
		// varrem uma forma para baixo — ainda ao longo da suspensão, mas com a
		// largura da roda. A esfera usa meia largura de roda, como no sample
		// VehicleConstraintTest do Jolt.
		switch (mTester) {
			case Tester::Sphere:
				mConstraint->SetVehicleCollisionTester(
						new VehicleCollisionTesterCastSphere(Layers::MOVING, 0.5f * kWheelWidth));
				break;
			case Tester::Cylinder:
				mConstraint->SetVehicleCollisionTester(new VehicleCollisionTesterCastCylinder(Layers::MOVING));
				break;
			default:
				mConstraint->SetVehicleCollisionTester(new VehicleCollisionTesterRay(Layers::MOVING));
		}

		w.system->AddConstraint(mConstraint);
		w.system->AddStepListener(mConstraint);
	}

	void Drive(World &w, bool go) override {
		auto *c = static_cast<WheeledVehicleController *>(mConstraint->GetController());
		if (go) {
			// Acelerador proporcional: o motor do WheeledVehicleController tem
			// curva de torque própria e sairia a 19 m/s se recebesse 1.0 fixo.
			// Segurar a velocidade-alvo é o que torna o ensaio comparável.
			float v = mBody->GetLinearVelocity().Dot(mBody->GetRotation().RotateAxisZ());
			float err = kTargetSpeed - v;
			float throttle = std::min(1.0f, std::max(0.0f, err));
			// O freio entra assim que passa do alvo, com ganho alto: com o pé fora
			// do acelerador a marcha lenta engatada ainda empurra o carro. Até
			// 3/nov ele só entrava acima de 2,0 m/s, e o lumped batia no degrau a
			// 1,6–1,9 m/s enquanto as outras montagens batiam a 1,5.
			float brake = std::min(1.0f, std::max(0.0f, -10.0f * err));
			c->SetDriverInput(throttle, 0.0f, brake, 0.0f);
		} else {
			c->SetDriverInput(0.0f, 0.0f, 0.0f, 1.0f);
		}
		w.bi->ActivateBody(mBody->GetID());
	}

	const char *DetailHeader() const override { return " susp0  susp1  susp2  susp3"; }

	void DetailRow(char *out, size_t n) const override {
		std::snprintf(out, n, " %6.3f %6.3f %6.3f %6.3f",
				(double)mConstraint->GetWheel(0)->GetSuspensionLength(),
				(double)mConstraint->GetWheel(1)->GetSuspensionLength(),
				(double)mConstraint->GetWheel(2)->GetSuspensionLength(),
				(double)mConstraint->GetWheel(3)->GetSuspensionLength());
	}

private:
	Tester mTester;
	Body *mBody = nullptr;
	Ref<VehicleConstraint> mConstraint;
};

// ---------------------------------------------------------------------------
// plataforma B · rocker — corpos e juntas de verdade
//
//   chassi
//    ├─ HingeConstraint livre ──→ braço esquerdo
//    │                             ├─ Hinge + motor → roda diant. esq
//    │                             └─ Hinge + motor → roda tras. esq
//    └─ HingeConstraint livre ──→ braço direito
//                                  ├─ Hinge + motor → roda diant. dir
//                                  └─ Hinge + motor → roda tras. dir
//
// Sem mola nenhuma: quem absorve o degrau é a GEOMETRIA. É esse o princípio do
// rocker-bogie, e é o que não cabe num modelo de corpo único.
// ---------------------------------------------------------------------------

class RockerRig final : public Rig {
public:
	explicit RockerRig(bool bogie) {
		mParams.bogie = bogie;
		mParams.friction = gFriction;
		mParams.box_lift = gBoxLift;
		if (gMotorTorque > 0.0f) {
			mParams.motor_torque = gMotorTorque;
		}
		mParams.motor_free_speed = gMotorFree;
	}

	const char *Name() const override { return mParams.bogie ? "bogie" : "rocker"; }
	float Slip() const override { return RockerSlip(mParts, mParams); }
	const Body *Chassis() const override { return mParts.chassis; }

	RVec3 FrontWheelCenter() const override {
		// Nas duas variantes a roda 0 é a dianteira do lado 0.
		return mParts.wheels[0]->GetCenterOfMassPosition();
	}

	void Build(World &w, RVec3Arg origin) override {
		// A montagem em si vive em src/rocker_rig.h, compartilhada com o nó do
		// Godot — o que aparece no vídeo é exatamente o que foi medido aqui.
		mParts = BuildRocker(*w.system, *w.bi, w.group_filter, origin, mParams);
	}

	void Drive(World &w, bool go) override {
		DriveRocker(mParts, *w.bi, mParams, go ? 1.0f : 0.0f, 0.0f, kTargetSpeed);
	}

	const char *DetailHeader() const override {
		return mParams.bogie ? " braco_e braco_d bogie_e bogie_d  torque"
							 : " braco_e braco_d  torque";
	}

	void DetailRow(char *out, size_t n) const override {
		float torque = 0.0f;
		for (int i = 0; i < mParts.num_wheels; ++i) {
			torque += std::abs(mParts.wheel_hinges[i]->GetTotalLambdaMotor());
		}
		const double a0 = RadiansToDegrees(mParts.arm_hinges[0]->GetCurrentAngle());
		const double a1 = RadiansToDegrees(mParts.arm_hinges[1]->GetCurrentAngle());
		if (mParams.bogie) {
			std::snprintf(out, n, "  %+6.2f  %+6.2f  %+6.2f  %+6.2f %8.1f", a0, a1,
					(double)RadiansToDegrees(mParts.bogie_hinges[0]->GetCurrentAngle()),
					(double)RadiansToDegrees(mParts.bogie_hinges[1]->GetCurrentAngle()),
					(double)torque);
		} else {
			std::snprintf(out, n, "  %+6.2f  %+6.2f %8.1f", a0, a1, (double)torque);
		}
	}

private:
	RockerParams mParams;
	RockerParts mParts;
};

// ---------------------------------------------------------------------------
// plataforma C · carro — o lumped com as rodas promovidas a corpo
//
//   chassi ─┬─ SixDOF (curso com mola, giro com motor) ──→ 4 rodas cilíndricas
//
// A pergunta do professor: a roda que é corpo, presa por junta e mola, colide
// com o degrau do jeito certo? Aqui a mola existe, ao contrário do rocker.
// ---------------------------------------------------------------------------

class CarRig final : public Rig {
public:
	/// buggy = true veste o carro com as medidas do modelo 3D (BuggyParams).
	explicit CarRig(bool buggy = false) : mBuggy(buggy), mParams(MeasuredParams(buggy)) {}

	const char *Name() const override { return mBuggy ? "buggy" : "carro"; }
	const Body *Chassis() const override { return mParts.chassis; }
	const CarParams &Params() const { return mParams; }
	float WheelRadius() const override { return mParams.wheel_radius; }
	float AxleZ() const override { return mParams.AxleZ(); }
	float Slip() const override { return CarSlip(mParts, mParams); }
	const CarParts *Car() const override { return &mParts; }

	RVec3 FrontWheelCenter() const override {
		// Roda 0 = dianteira do lado 0, como nas outras montagens.
		return mParts.wheels[0]->GetCenterOfMassPosition();
	}

	void Build(World &w, RVec3Arg origin) override {
		// A roda nasce com a suspensão toda estendida, 0,68 m abaixo do chassi.
		// Na altura de nascimento comum (0,75 m) ela nasceria 23 cm dentro do
		// chão; sobe o chassi só o bastante para a roda nascer encostando. O
		// lumped não precisa disso porque a roda dele não é corpo.
		const float wheel_y = (float)origin.GetY() + mParams.AttachY() - mParams.susp_max;
		const float lift = std::max(0.0f, mParams.wheel_radius - wheel_y);
		mParts = BuildCar(*w.system, *w.bi, w.group_filter, origin + RVec3(0, Real(lift), 0), mParams);
		if (gSpringHz > 0.0f) {
			// Mola mais dura afunda menos e subiria o centro de massa junto. O alvo
			// desce o que falta: k·(x0 − alvo) = k_padrão·x0, com x0 de sempre.
			const float sag = CarParams().StaticSag();
			for (auto &c : mParts.joints) {
				c->SetTargetPositionCS(Vec3(0, sag - mParams.StaticSag(), 0));
			}
		}
	}

	void Drive(World &w, bool go) override {
		DriveCar(mParts, *w.bi, mParams, go ? 1.0f : 0.0f, 0.0f, kTargetSpeed);
	}

	const char *DetailHeader() const override { return "  comp0  comp1  comp2  comp3  torque  tras_y  tras_z"; }

	void DetailRow(char *out, size_t n) const override {
		float torque = 0.0f;
		for (int i = 0; i < kCarWheels; ++i) {
			torque += std::abs(mParts.joints[i]->GetTotalLambdaMotorRotation().GetX());
		}
		// Centro da roda traseira do lado 0 (roda 1): mostra qual eixo trava.
		const RVec3 rear = mParts.wheels[1]->GetCenterOfMassPosition();
		std::snprintf(out, n, " %6.3f %6.3f %6.3f %6.3f %7.1f %7.3f %7.3f",
				(double)mParts.Compression(0), (double)mParts.Compression(1),
				(double)mParts.Compression(2), (double)mParts.Compression(3), (double)torque,
				(double)rear.GetY(), (double)rear.GetZ());
	}

private:
	bool mBuggy;
	CarParams mParams;
	CarParts mParts;

	static CarParams MeasuredParams(bool buggy) {
		CarParams p = buggy ? BuggyParams() : CarParams();
		// A manobra nunca esterça, e o esterço é uma junta complacente (motor de
		// posição a 10 Hz): com 1 sub-passo ele deixava a dianteira 2,5° torta e
		// o carro derivava 0,7 m de lado em chão plano. Medido sem esterço; a
		// pista da cena dos testadores usa max_steer_deg = 0 também.
		p.max_steer_deg = 0.0f;
		p.friction = gFriction;
		const float axle = gCarAxle > 0.0f ? gCarAxle : p.AxleZ();
		if (gCarRadius > 0.0f) {
			p.wheel_radius = gCarRadius;
		}
		if (gCarTrack > 0.0f) {
			p.half_width = gCarTrack;
		}
		p.half_length = axle + 2.0f * p.wheel_radius; // AxleZ() fica = axle
		if (gMotorTorque > 0.0f) {
			p.motor_torque = gMotorTorque;
		}
		p.motor_free_speed = gMotorFree;
		if (gSpringHz > 0.0f) {
			p.spring_hz = gSpringHz;
		}
		p.box_half_length = 0.5f * gCarBoxLength;
		p.box_half_width = 0.5f * gCarBoxWidth;
		return p;
	}
};

// ---------------------------------------------------------------------------
// --forces: quem empurra quem, sub-passo a sub-passo
//
// Três fontes independentes: o contato sai do cache do Jolt (contact_impulses.h),
// a junta sai dos lambdas dela, e o movimento sai da velocidade dos corpos antes
// e depois do Update. Nenhuma é deduzida das outras, então o resíduo de
// "soma das forças − massa × aceleração" testa a medida de verdade.
//
// Eixos: z para a frente, y para cima. Forças em N, somadas nas duas rodas do
// eixo. A tangencial é positiva no sentido em que a tração leva o carro: para a
// frente no piso, para cima na face do degrau.
// ---------------------------------------------------------------------------

class ForceRecorder {
public:
	ForceRecorder(const char *path, PhysicsSystem &sys, const CarParts &car, BodyID step)
			: mSystem(sys), mStep(step) {
		mBodies[0] = car.chassis;
		for (int i = 0; i < kCarWheels; ++i) {
			mBodies[1 + i] = car.wheels[i];
			mJoints[i] = car.joints[i];
		}
		mFile = std::fopen(path, "w");
		if (mFile == nullptr) {
			std::fprintf(stderr, "--forces: não consegui abrir %s\n", path);
			std::exit(2);
		}
		std::fprintf(mFile, "t,eixo,quina_n,quina_t,quina_nz,quina_ny,piso_n,piso_t,junta_z,junta_y,mola,batente,torque,"
							"roda_z,roda_y,roda_az,roda_ay,cm_z,cm_y,arfagem,cm_az,cm_ay,chassi_contato,"
							"res_roda,res_chassi,res_carro\n");
	}
	~ForceRecorder() { std::fclose(mFile); }

	/// Antes do Update: normais e eixos das juntas valem na pose do início.
	void Before() {
		for (int b = 0; b < kBodies; ++b) {
			mVel[b] = mBodies[b]->GetLinearVelocity();
			mRot[b] = mBodies[b]->GetRotation();
		}
	}

	void After(float dt) {
		mTime += dt;
		const Vec3 g = mSystem.GetGravity();
		Vec3 contact[kBodies];
		for (Vec3 &c : contact) {
			c = Vec3::sZero();
		}
		Axle axle[2];
		float chassis_contact = 0.0f;

		for (const ContactImpulse &c : mReader.Capture(mSystem)) {
			// O carro não colide consigo mesmo, então um dos dois é cenário.
			const int b2 = Find(c.body2), b1 = Find(c.body1);
			const int b = b2 >= 0 ? b2 : b1;
			if (b < 0) {
				continue;
			}
			Vec3 normal, n, t;
			c.Resolve(b2 >= 0 ? mRot[b2] : Quat::sIdentity(), normal, n, t); // o cenário nunca gira
			const float sign = b2 >= 0 ? 1.0f : -1.0f;
			normal *= sign;
			n *= sign / dt;
			t *= sign / dt;
			contact[b] += n + t;
			if (b == 0) {
				chassis_contact += n.Length();
				continue;
			}
			Axle &a = axle[CarParts::IsFront(b - 1) ? 0 : 1];
			// Tangente no plano do movimento: a normal girada um quarto de volta.
			const float along = t.Dot(Vec3(0, -normal.GetZ(), normal.GetY()));
			if ((b2 >= 0 ? c.body1 : c.body2) == mStep) {
				a.edge_n += n.Length();
				a.edge_t += along;
				a.edge_dir += n;
			} else {
				a.floor_n += n.Length();
				a.floor_t += along;
			}
		}

		Vec3 on_chassis = contact[0];
		Vec3 total = contact[0];
		float mass = 0.0f, res_wheel = 0.0f;
		Vec3 cm = Vec3::sZero(), momentum0 = Vec3::sZero(), momentum1 = Vec3::sZero();
		for (int b = 0; b < kBodies; ++b) {
			const float m = Mass(b);
			mass += m;
			cm += m * Vec3(mBodies[b]->GetCenterOfMassPosition());
			momentum0 += m * mVel[b];
			momentum1 += m * mBodies[b]->GetLinearVelocity();
		}
		cm /= mass;

		Vec3 drag = Vec3::sZero();
		for (int i = 0; i < kCarWheels; ++i) {
			const SixDOFConstraint *j = mJoints[i];
			// A junta é montada com os eixos do mundo e o chassi nasce sem rotação:
			// os eixos dela são os do chassi.
			const Vec3 spring = mRot[0] * j->GetTotalLambdaMotorTranslation() / dt;
			const Vec3 guide = mRot[0] * j->GetTotalLambdaPosition() / dt;
			const Vec3 joint = spring + guide;
			on_chassis -= joint;
			total += contact[1 + i];
			drag += Drag(1 + i, g, dt);
			const Vec3 acc = (mBodies[1 + i]->GetLinearVelocity() - mVel[1 + i]) / dt;
			const Vec3 rest = contact[1 + i] + joint + Mass(1 + i) * g + Drag(1 + i, g, dt) - Mass(1 + i) * acc;
			res_wheel = std::max(res_wheel, rest.Length());

			Axle &a = axle[CarParts::IsFront(i) ? 0 : 1];
			a.joint += joint;
			a.spring += j->GetTotalLambdaMotorTranslation().GetY() / dt;
			a.stop += j->GetTotalLambdaPosition().GetY() / dt;
			a.torque += j->GetTotalLambdaMotorRotation().GetX() / dt;
			a.center += 0.5f * Vec3(mBodies[1 + i]->GetCenterOfMassPosition());
			a.acc += 0.5f * acc;
		}
		const Vec3 chassis_acc = (mBodies[0]->GetLinearVelocity() - mVel[0]) / dt;
		const float res_chassis = (on_chassis + Mass(0) * g + Drag(0, g, dt) - Mass(0) * chassis_acc).Length();
		const float res_car = (total + mass * g + drag + Drag(0, g, dt) - (momentum1 - momentum0) / dt).Length();
		const Vec3 cm_acc = (momentum1 - momentum0) / (mass * dt);
		const Vec3 fwd = mBodies[0]->GetRotation().RotateAxisZ();
		const float pitch = std::atan2(fwd.GetY(), fwd.GetZ());

		for (int e = 0; e < 2; ++e) {
			const Axle &a = axle[e];
			const Vec3 dir = a.edge_dir.NormalizedOr(Vec3::sZero());
			const double v[] = { a.edge_n, a.edge_t, dir.GetZ(), dir.GetY(), a.floor_n, a.floor_t,
				a.joint.GetZ(), a.joint.GetY(), a.spring, a.stop, a.torque, a.center.GetZ(), a.center.GetY(),
				a.acc.GetZ(), a.acc.GetY(), cm.GetZ(), cm.GetY(), pitch, cm_acc.GetZ(), cm_acc.GetY(),
				chassis_contact, res_wheel, res_chassis, res_car };
			std::fprintf(mFile, "%.6f,%s", mTime, e == 0 ? "diant" : "tras");
			for (double x : v) {
				std::fprintf(mFile, ",%.7g", x);
			}
			std::fputc('\n', mFile);
		}
	}

private:
	static constexpr int kBodies = 1 + kCarWheels; // 0 = chassi

	struct Axle {
		float edge_n = 0, edge_t = 0, floor_n = 0, floor_t = 0, spring = 0, stop = 0, torque = 0;
		Vec3 edge_dir = Vec3::sZero(), joint = Vec3::sZero(), center = Vec3::sZero(), acc = Vec3::sZero();
	};

	PhysicsSystem &mSystem;
	BodyID mStep;
	const Body *mBodies[kBodies] = {};
	const SixDOFConstraint *mJoints[kCarWheels] = {};
	Vec3 mVel[kBodies];
	Quat mRot[kBodies];
	ContactImpulseReader mReader;
	FILE *mFile = nullptr;
	double mTime = 0.0;

	int Find(BodyID id) const {
		for (int b = 0; b < kBodies; ++b) {
			if (mBodies[b]->GetID() == id) {
				return b;
			}
		}
		return -1;
	}
	float Mass(int b) const { return 1.0f / mBodies[b]->GetMotionProperties()->GetInverseMass(); }
	/// O amortecimento linear do Jolt (0,05 1/s por padrão) como força:
	/// ele multiplica a velocidade, já com a gravidade do passo, por (1 − c·dt).
	Vec3 Drag(int b, Vec3Arg g, float dt) const {
		const float c = mBodies[b]->GetMotionProperties()->GetLinearDamping();
		return -Mass(b) * c * (mVel[b] + g * dt);
	}
};

// ---------------------------------------------------------------------------
// o ensaio
// ---------------------------------------------------------------------------

/// Descrição do motor em uso, para o cabeçalho das tabelas.
static const char *MotorLabel() {
	static char buf[96];
	if (gMotorFree > 0.0f) {
		std::snprintf(buf, sizeof buf, "DC %.0f N·m parado, zero a %.2f m/s", (double)(gMotorTorque > 0.0f ? gMotorTorque : 3.0e4f), (double)gMotorFree);
	} else {
		std::snprintf(buf, sizeof buf, "torque constante %.0f N·m", (double)(gMotorTorque > 0.0f ? gMotorTorque : 3.0e4f));
	}
	return buf;
}

struct TrialResult {
	float max_tilt = 0.0f;
	float tilt_at_obstacle = 0.0f;
	float start_z = 0.0f;
	float final_z = 0.0f;
	float final_height = 0.0f;
	bool climbed = false;
	float cross_time = -1.0f; ///< s desde a partida até a roda traseira passar da face
	/// Quanto a roda dianteira se sobrepôs ao degrau (m), no perfil lateral.
	/// Roda que colide de verdade fica perto de 0; roda de raio atravessa.
	float max_penetration = 0.0f;
	/// Maior velocidade vertical da roda dianteira na subida (m/s): o "pulo".
	/// Medida pela diferença de altura entre quadros, que vale tanto para a
	/// roda de verdade quanto para a roda da VehicleConstraint, que não é corpo.
	float max_vy = 0.0f;
	/// Patinação média das rodas na manobra (do arranque até a ponta da laje).
	float mean_slip = -1.0f;
	double step_us_min = 1e18, step_us_med = 0.0, step_us_max = 0.0;
};

static TrialResult RunTrial(Rig &rig, float step_height, int total_steps, bool verbose,
		int vsteps, int psteps, int substeps) {
	TempAllocatorImpl temp_allocator(16 * 1024 * 1024);
	JobSystemThreadPool job_system(cMaxPhysicsJobs, cMaxPhysicsBarriers,
			gThreads >= 0 ? gThreads : (int)std::max(1u, std::thread::hardware_concurrency() - 1));

	BPLayerInterfaceImpl bpl;
	ObjectVsBroadPhaseLayerFilterImpl obvbp;
	ObjectLayerPairFilterImpl obvob;

	PhysicsSystem physics_system;
	physics_system.Init(1024, 0, 1024, 1024, bpl, obvbp, obvob);
	physics_system.SetGravity(Vec3(0.0f, -gGravity, 0.0f));

	// Os botões de custo do solver. Ficam expostos porque a razão de massa deste
	// tipo de montagem (chassi pesado pendurado em braços leves) é justamente o
	// caso em que o solver iterativo precisa de mais insistência.
	PhysicsSettings settings = physics_system.GetPhysicsSettings();
	settings.mNumVelocitySteps = vsteps;
	settings.mNumPositionSteps = psteps;
	if (gSlop >= 0.0f) {
		settings.mPenetrationSlop = gSlop;
	}
	if (!gContactCache) {
		settings.mUseBodyPairContactCache = false;
	}
	physics_system.SetPhysicsSettings(settings);

	World w;
	w.system = &physics_system;
	w.bi = &physics_system.GetBodyInterface();
	w.group_filter = MakeRockerGroupFilter(16);

	BodyID step_id;
	// --- chão ---------------------------------------------------------------
	{
		BodyCreationSettings floor(new BoxShape(Vec3(100.0f, 1.0f, 100.0f)),
				RVec3(0.0_r, -1.0_r, 0.0_r), Quat::sIdentity(),
				EMotionType::Static, Layers::NON_MOVING);
		floor.mFriction = gFriction;
		Body *b = w.bi->CreateBody(floor);
		w.bi->AddBody(b->GetID(), EActivation::DontActivate);
	}

	// --- o degrau -----------------------------------------------------------
	const float obstacle_z = 6.0f;
	if (step_height > 0.0f) {
		BodyCreationSettings step(
				new BoxShape(Vec3(20.0f, 0.5f * step_height, 4.0f),
						gEdgeRadius >= 0.0f ? gEdgeRadius : cDefaultConvexRadius),
				RVec3(0.0_r, Real(0.5f * step_height), Real(obstacle_z + 4.0f)),
				Quat::sIdentity(), EMotionType::Static, Layers::NON_MOVING);
		step.mFriction = gFriction;
		Body *b = w.bi->CreateBody(step);
		step_id = b->GetID();
		w.bi->AddBody(b->GetID(), EActivation::DontActivate);
	}

	// --- a plataforma -------------------------------------------------------
	// Nasce um pouco acima do chão, com o MESMO valor para todas as montagens:
	// se a queda inicial fosse diferente, ela já criaria diferença de inclinação.
	// A exceção é o carro, que sobe o próprio chassi até a roda-corpo nascer
	// encostando (CarRig::Build); o segundo de assentamento absorve a diferença.
	rig.Build(w, RVec3(0.0_r, Real(kSpawnHeight), 0.0_r));

	physics_system.OptimizeBroadPhase();

	std::unique_ptr<ForceRecorder> forces;
	if (gForcesPath != nullptr) {
		forces = std::make_unique<ForceRecorder>(gForcesPath, physics_system, *rig.Car(), step_id);
	}

	TrialResult r;
	r.start_z = (float)rig.Chassis()->GetPosition().GetZ();

	std::vector<double> timings;
	timings.reserve(total_steps);

	char detail[128];
	float prev_wheel_y = -1e9f;
	double slip_sum = 0.0;
	int slip_n = 0;

	if (verbose) {
		std::printf("\n  passo |   z    | altura | incl.° |%s\n", rig.DetailHeader());
		std::printf("  ------+--------+--------+--------+%s\n",
				"---------------------------");
	}

	for (int step = 1; step <= total_steps; ++step) {
		const bool go = step > kSettleSteps;
		rig.Drive(w, go);

		auto t0 = std::chrono::steady_clock::now();
		// Sub-passos: o mesmo quadro dividido em N updates menores. É o botão
		// principal de fidelidade, e o que aproxima do passo curto do GDChrono.
		for (int sub = 0; sub < substeps; ++sub) {
			if (forces) {
				forces->Before();
			}
			physics_system.Update(kDeltaTime / substeps, 1, &temp_allocator, &job_system);
			if (forces) {
				forces->After(kDeltaTime / substeps);
			}
		}
		auto t1 = std::chrono::steady_clock::now();
		timings.push_back(std::chrono::duration<double, std::micro>(t1 - t0).count());

		const float tilt = rig.TiltDegrees();
		const float z = (float)rig.Chassis()->GetPosition().GetZ();

		// Só conta inclinação depois de assentar e enquanto está dirigindo. E só
		// até a roda dianteira chegar perto da ponta final da laje: descer dela
		// do outro lado é outra manobra, e com o ensaio longo da varredura a
		// queda contaminava a inclinação máxima.
		if (go && step_height > 0.0f && z < obstacle_z + 6.0f) {
			// Penetração: quanto o círculo da roda (vista lateral, plano z-y) se
			// sobrepõe ao retângulo do degrau. Rolar por cima da quina não conta —
			// só a roda que está DENTRO do degrau. Centro dentro do degrau conta
			// como raio inteiro mais a profundidade.
			RVec3 wc = rig.FrontWheelCenter();
			const float zc = (float)wc.GetZ(), yc = (float)wc.GetY();
			const float z0 = obstacle_z, z1 = obstacle_z + 8.0f;
			const float dz = std::max({ z0 - zc, 0.0f, zc - z1 });
			const float dy = std::max({ 0.0f - yc, 0.0f, yc - step_height });
			float pen;
			if (dz == 0.0f && dy == 0.0f) {
				pen = rig.WheelRadius() + std::min({ zc - z0, z1 - zc, yc, step_height - yc });
			} else {
				pen = rig.WheelRadius() - std::sqrt(dz * dz + dy * dy);
			}
			r.max_penetration = std::max(r.max_penetration, pen);
			if (prev_wheel_y > -1e8f) {
				r.max_vy = std::max(r.max_vy, (yc - prev_wheel_y) / kDeltaTime);
			}
			prev_wheel_y = yc;
		}
		if (go && z < obstacle_z + 6.0f) {
			const float slip = rig.Slip();
			if (slip >= -0.99f) {
				slip_sum += slip;
				++slip_n;
			}
			r.max_tilt = std::max(r.max_tilt, tilt);
			if (std::abs(z - obstacle_z) < 0.5f) {
				r.tilt_at_obstacle = std::max(r.tilt_at_obstacle, tilt);
			}
		}

		// A travessia termina quando a roda TRASEIRA passa da face do degrau —
		// o mesmo critério de "subiu". Tempo acima dos ~5,1 s de andar livre é
		// o tempo que a montagem passou brigando com a face.
		if (go && r.cross_time < 0.0f && step_height > 0.0f
				&& z > obstacle_z + rig.AxleZ() + rig.WheelRadius()) {
			r.cross_time = (step - kSettleSteps) * kDeltaTime;
		}

		if (verbose && step % 30 == 0) {
			rig.DetailRow(detail, sizeof(detail));
			std::printf("  %5d | %6.2f | %6.3f | %6.2f |%s\n", step, (double)z,
					(double)rig.Chassis()->GetPosition().GetY(), (double)tilt, detail);
		}
	}

	r.mean_slip = slip_n > 0 ? (float)(slip_sum / slip_n) : -1.0f;
	r.final_z = (float)rig.Chassis()->GetPosition().GetZ();
	r.final_height = (float)rig.Chassis()->GetPosition().GetY();
	// Subiu = a roda TRASEIRA passou da face do degrau. Só o chassi passar
	// não basta: no rocker-bogie a frente pode estar em cima com a traseira
	// ainda presa embaixo.
	r.climbed = step_height > 0.0f && r.final_z > obstacle_z + rig.AxleZ() + rig.WheelRadius();

	std::sort(timings.begin(), timings.end());
	r.step_us_min = timings.front();
	r.step_us_med = timings[timings.size() / 2];
	r.step_us_max = timings.back();

	return r;
}

// ---------------------------------------------------------------------------

/// Lê o número de "--opcao=X"; texto que não é número ou é negativo encerra.
static float NonNegative(const char *arg, int prefix) {
	char *end = nullptr;
	const float v = std::strtof(arg + prefix, &end);
	if (end == arg + prefix || *end != '\0' || !(v >= 0.0f)) {
		std::fprintf(stderr, "valor inválido em %s\n", arg);
		std::exit(2);
	}
	return v;
}

int main(int argc, char **argv) {
	const char *rig_name = "both";
	float step_height = 0.20f;
	int total_steps = 420; // 7 s
	bool verbose = true;
	int vsteps = 10; // padrão do Jolt
	int psteps = 2;  // padrão do Jolt
	int substeps = 1;
	bool sweep = false;
	bool testers = false;
	int sweep_max_cm = 50; // --sweep-max: maior degrau da varredura (cm)
	int sweep_min_cm = 10; // --sweep-min
	int sweep_inc_cm = 5;  // --sweep-inc
	bool show_slip = false; // --show-slip: a varredura mostra a patinação média no lugar da inclinação
	Tester tester = Tester::Ray;

	for (int i = 1; i < argc; ++i) {
		if (std::strncmp(argv[i], "--rig=", 6) == 0) {
			rig_name = argv[i] + 6;
		} else if (std::strncmp(argv[i], "--step-height=", 14) == 0) {
			step_height = (float)std::atof(argv[i] + 14);
		} else if (std::strncmp(argv[i], "--steps=", 8) == 0) {
			total_steps = std::atoi(argv[i] + 8);
		} else if (std::strncmp(argv[i], "--vsteps=", 9) == 0) {
			vsteps = std::atoi(argv[i] + 9);
		} else if (std::strncmp(argv[i], "--psteps=", 9) == 0) {
			psteps = std::atoi(argv[i] + 9);
		} else if (std::strncmp(argv[i], "--substeps=", 11) == 0) {
			substeps = std::atoi(argv[i] + 11);
		} else if (std::strcmp(argv[i], "--quiet") == 0) {
			verbose = false;
		} else if (std::strncmp(argv[i], "--tester=", 9) == 0) {
			const char *t = argv[i] + 9;
			tester = std::strcmp(t, "cilindro") == 0 ? Tester::Cylinder
					: std::strcmp(t, "esfera") == 0	 ? Tester::Sphere
													 : Tester::Ray;
		} else if (std::strncmp(argv[i], "--susp-lift=", 12) == 0) {
			gSuspLift = (float)std::atof(argv[i] + 12);
		} else if (std::strncmp(argv[i], "--susp-min=", 11) == 0) {
			gSuspMin = (float)std::atof(argv[i] + 11);
		} else if (std::strncmp(argv[i], "--friction=", 11) == 0) {
			gFriction = (float)std::atof(argv[i] + 11);
		} else if (std::strncmp(argv[i], "--speed=", 8) == 0) {
			kTargetSpeed = (float)std::atof(argv[i] + 8);
		} else if (std::strncmp(argv[i], "--gravity=", 10) == 0) {
			gGravity = (float)std::atof(argv[i] + 10);
		} else if (std::strncmp(argv[i], "--motor-torque=", 15) == 0) {
			gMotorTorque = (float)std::atof(argv[i] + 15);
		} else if (std::strncmp(argv[i], "--motor-free=", 13) == 0) {
			gMotorFree = (float)std::atof(argv[i] + 13);
		} else if (std::strncmp(argv[i], "--sweep-min=", 12) == 0) {
			sweep_min_cm = std::atoi(argv[i] + 12);
		} else if (std::strncmp(argv[i], "--sweep-inc=", 12) == 0) {
			sweep_inc_cm = std::max(1, std::atoi(argv[i] + 12));
		} else if (std::strcmp(argv[i], "--show-slip") == 0) {
			show_slip = true;
		} else if (std::strncmp(argv[i], "--car-box=", 10) == 0) {
			std::sscanf(argv[i] + 10, "%f,%f", &gCarBoxLength, &gCarBoxWidth);
		} else if (std::strncmp(argv[i], "--car-radius=", 13) == 0) {
			gCarRadius = (float)std::atof(argv[i] + 13);
		} else if (std::strncmp(argv[i], "--car-axle=", 11) == 0) {
			gCarAxle = (float)std::atof(argv[i] + 11);
		} else if (std::strncmp(argv[i], "--car-track=", 12) == 0) {
			gCarTrack = (float)std::atof(argv[i] + 12);
		} else if (std::strncmp(argv[i], "--box-lift=", 11) == 0) {
			gBoxLift = (float)std::atof(argv[i] + 11);
		} else if (std::strncmp(argv[i], "--sweep-max=", 12) == 0) {
			sweep_max_cm = std::atoi(argv[i] + 12);
		} else if (std::strcmp(argv[i], "--testers") == 0) {
			testers = true;
		} else if (std::strcmp(argv[i], "--sweep") == 0) {
			sweep = true;
		} else if (std::strncmp(argv[i], "--forces=", 9) == 0) {
			gForcesPath = argv[i] + 9;
		} else if (std::strncmp(argv[i], "--threads=", 10) == 0) {
			gThreads = (int)NonNegative(argv[i], 10);
		} else if (std::strncmp(argv[i], "--edge-radius=", 14) == 0) {
			gEdgeRadius = NonNegative(argv[i], 14);
		} else if (std::strncmp(argv[i], "--slop=", 7) == 0) {
			gSlop = NonNegative(argv[i], 7);
		} else if (std::strcmp(argv[i], "--no-contact-cache") == 0) {
			gContactCache = false;
		} else if (std::strncmp(argv[i], "--spring-hz=", 12) == 0) {
			gSpringHz = NonNegative(argv[i], 12);
			if (gSpringHz == 0.0f) {
				std::fprintf(stderr, "--spring-hz precisa ser maior que zero\n");
				return 2;
			}
		}
	}
	const bool one_car = std::strcmp(rig_name, "carro") == 0 || std::strcmp(rig_name, "buggy") == 0;
	if (gForcesPath != nullptr && (!one_car || sweep || testers)) {
		std::fprintf(stderr, "--forces só vale com --rig=carro ou --rig=buggy, sem --sweep nem --testers\n");
		return 2;
	}

	RegisterDefaultAllocator();
	Trace = TraceImpl;
	JPH_IF_ENABLE_ASSERTS(AssertFailed = AssertFailedImpl;)
	Factory::sInstance = new Factory();
	RegisterTypes();

	auto wants = [rig_name](const char *name) {
		if (std::strcmp(rig_name, "all") == 0) {
			return true;
		}
		if (std::strcmp(rig_name, "both") == 0) {
			return std::strcmp(name, "lumped") == 0 || std::strcmp(name, "rocker") == 0;
		}
		return std::strcmp(rig_name, name) == 0;
	};

	if (testers) {
		// A pergunta do professor: o problema do raio é ele enxergar um ponto
		// só. Trocar por uma forma resolve? As montagens articuladas, em que a
		// roda é um cilindro de verdade, entram como referência.
		const int n = std::max(total_steps, 720);
		std::printf("=== testadores de colisão · %d passos · %d sub-passo(s) · atrito %.2f ===\n", n, substeps, (double)gFriction);
		std::printf("    penetração = quanto a roda dianteira se sobrepõe ao degrau (perfil lateral)\n");
		std::printf("    pulo = maior velocidade vertical da roda dianteira na subida\n\n");
		std::printf("degrau | montagem          | subiu | travessia | incl.máx | penetração | pulo\n");
		std::printf("-------+-------------------+-------+-----------+----------+------------+---------\n");
		const float alturas[] = { 0.10f, 0.20f, 0.30f, 0.40f, 0.50f };
		for (float h : alturas) {
			for (int k = 0; k < 7; ++k) {
				LumpedRig ray(Tester::Ray), sphere(Tester::Sphere), cyl(Tester::Cylinder);
				RockerRig rocker(false), bogie(true);
				CarRig car, buggy(true);
				Rig *rig = k == 0 ? (Rig *)&ray : k == 1 ? (Rig *)&sphere : k == 2 ? (Rig *)&cyl
						: k == 3 ? (Rig *)&rocker : k == 4 ? (Rig *)&bogie : k == 5 ? (Rig *)&car : (Rig *)&buggy;
				char nome[32];
				std::snprintf(nome, sizeof nome, "%s", k < 3 ? "" : rig->Name());
				if (k < 3) {
					std::snprintf(nome, sizeof nome, "lumped · %s", TesterName((Tester)k));
				}
				TrialResult r = RunTrial(*rig, h, n, false, vsteps, psteps, substeps);
				char trav[16] = "—";
				if (r.climbed) {
					std::snprintf(trav, sizeof trav, "%.1f s", (double)r.cross_time);
				}
				std::printf("%.2f m | %-17s | %-5s | %9s | %7.2f° | %7.3f m  | %4.2f m/s\n",
						(double)h, nome, r.climbed ? "sim" : "NAO", trav, (double)r.max_tilt,
						(double)r.max_penetration, (double)r.max_vy);
			}
			std::printf("-------+-------------------+-------+-----------+----------+------------+---------\n");
			std::fflush(stdout);
		}
	} else if (sweep) {
		// A varredura responde de uma vez até onde cada montagem sobe. Roda
		// sempre as quatro, calada, e com mais tempo de manobra: quem sobe devagar
		// não pode ser contado como quem não sobe.
		const int sweep_steps = std::max(total_steps, 720); // 12 s
		std::printf("=== varredura de degrau · %d passos · solver %d vel · %d pos · %d sub-passo(s) · atrito %.2f ===\n",
				sweep_steps, vsteps, psteps, substeps, (double)gFriction);
		std::printf("    gravidade %.2f m/s² · motor %s · velocidade %.2f m/s\n", (double)gGravity, MotorLabel(), (double)kTargetSpeed);
		{
			// O "andar livre" depende do entre-eixos e do raio de cada montagem:
			// a régua do "subiu" é obstacle_z + AxleZ + r. Compare o tempo de
			// travessia de cada uma com o andar livre DELA.
			const CarParams bp = BuggyParams();
			std::printf("    subiu = a roda traseira passou da face · tempo de travessia (andar livre: %.2f s; buggy %.2f s) · inclinação máxima\n\n",
					(double)((kAxleZ + kWheelRadius + 6.0f) / kTargetSpeed),
					(double)((bp.AxleZ() + bp.wheel_radius + 6.0f) / kTargetSpeed));
		}
		std::printf("degrau  |        lumped         |        rocker         |        bogie          |        carro          |        buggy\n");
		std::printf("--------+-----------------------+-----------------------+-----------------------+-----------------------+-----------------------\n");
		for (int hi = sweep_min_cm; hi <= sweep_max_cm; hi += sweep_inc_cm) {
			const float h = hi / 100.0f;
			LumpedRig lumped;
			RockerRig rocker(false);
			RockerRig bogie(true);
			CarRig car, buggy(true);
			Rig *rigs[] = { &lumped, &rocker, &bogie, &car, &buggy };
			std::printf("%.2f m ", (double)h);
			for (Rig *rig : rigs) {
				// --rig=carro,buggy limita a varredura; "both"/"all" rodam as cinco.
				const bool every = std::strcmp(rig_name, "both") == 0 || std::strcmp(rig_name, "all") == 0;
				if (!every && std::strstr(rig_name, rig->Name()) == nullptr) {
					std::printf(" |          —           ");
					continue;
				}
				TrialResult r = RunTrial(*rig, h, sweep_steps, false, vsteps, psteps, substeps);
				char last[16];
				if (show_slip) {
					std::snprintf(last, sizeof last, "%6.2f ", (double)r.mean_slip);
				} else {
					std::snprintf(last, sizeof last, "%6.2f°", (double)r.max_tilt);
				}
				if (r.climbed) {
					std::printf(" | sim %5.1f s  %s ", (double)r.cross_time, last);
				} else {
					std::printf(" | NAO    —     %s ", last);
				}
			}
			std::printf("\n");
			std::fflush(stdout);
		}
	} else {
		std::printf("=== banco de ensaio · degrau de %.2f m · %d passos ===\n",
				(double)step_height, total_steps);
		std::printf("    atrito chao/roda %.2f · velocidade-alvo %.1f m/s · massa total %.0f kg\n",
				(double)gFriction, (double)kTargetSpeed, (double)kTotalMass);
		std::printf("    solver: %d vel · %d pos · %d sub-passo(s) por quadro\n",
				vsteps, psteps, substeps);

		struct Row {
			const char *name;
			TrialResult r;
		};
		std::vector<Row> rows;

		if (wants("lumped")) {
			std::printf("\n--- lumped · VehicleConstraint, um corpo -------------------\n");
			LumpedRig rig(tester);
			rows.push_back({"lumped", RunTrial(rig, step_height, total_steps, verbose, vsteps, psteps, substeps)});
		}
		if (wants("rocker")) {
			std::printf("\n--- rocker · 7 corpos, 6 juntas ----------------------------\n");
			RockerRig rig(false);
			rows.push_back({"rocker", RunTrial(rig, step_height, total_steps, verbose, vsteps, psteps, substeps)});
		}
		if (wants("bogie")) {
			std::printf("\n--- bogie · 11 corpos, 10 juntas ---------------------------\n");
			RockerRig rig(true);
			rows.push_back({"bogie", RunTrial(rig, step_height, total_steps, verbose, vsteps, psteps, substeps)});
		}
		if (wants("carro")) {
			std::printf("\n--- carro · 5 corpos, 4 juntas com mola -------------------\n");
			CarRig rig;
			const CarParams &cp = rig.Params();
			// A conta que a mola parada tem que bater: comp0..3 no fim do
			// assentamento ≈ afundamento esperado.
			std::printf("    mola: %.0f kg por roda · %.1f Hz · %.1f → k = %.0f N/m · c = %.0f N·s/m · afunda %.3f m parado\n",
					(double)cp.SprungMassPerWheel(), (double)cp.spring_hz, (double)cp.spring_damping,
					(double)cp.Stiffness(), (double)cp.Damping(), (double)cp.StaticSag());
			rows.push_back({"carro", RunTrial(rig, step_height, total_steps, verbose, vsteps, psteps, substeps)});
		}
		if (wants("buggy")) {
			std::printf("\n--- buggy · o carro com as medidas do Buggy_2 -------------\n");
			CarRig rig(true);
			const CarParams &cp = rig.Params();
			std::printf("    roda r=%.3f m · bitola %.3f m · entre-eixos %.3f m · mola %.0f N/m\n",
					(double)cp.wheel_radius, (double)(2 * cp.half_width), (double)(2 * cp.AxleZ()), (double)cp.Stiffness());
			rows.push_back({"buggy", RunTrial(rig, step_height, total_steps, verbose, vsteps, psteps, substeps)});
		}

		std::printf("\n=== resumo ===\n");
		std::printf("    gravidade %.2f m/s² · motor %s\n", (double)gGravity, MotorLabel());
		std::printf("plataforma | incl.max | incl.@degrau | z final | alt.final | subiu | us/quadro (min/med/max) | slip méd\n");
		std::printf("-----------+----------+--------------+---------+-----------+-------+-------------------------+---------\n");
		for (const Row &row : rows) {
			std::printf("%-10s | %7.2f° | %11.2f° | %7.2f | %9.3f | %-5s | %6.1f %6.1f %7.1f | %6.2f\n",
					row.name, (double)row.r.max_tilt, (double)row.r.tilt_at_obstacle,
					(double)row.r.final_z, (double)row.r.final_height,
					row.r.climbed ? "sim" : "NAO",
					row.r.step_us_min, row.r.step_us_med, row.r.step_us_max,
					(double)row.r.mean_slip);
		}
	}

	UnregisterTypes();
	delete Factory::sInstance;
	Factory::sInstance = nullptr;
	return 0;
}
