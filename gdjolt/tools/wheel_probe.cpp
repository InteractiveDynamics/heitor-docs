// Uma roda, uma quina e um binário puro. Ver a dedução em results/roda-degrau/deducao.md.
// Compilar com tools/build_probe.sh wheel_probe. Unidades SI.
#include <Jolt/Jolt.h>
#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Collision/CollideShape.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/Shape/CylinderShape.h>
#include <Jolt/Physics/Collision/Shape/SphereShape.h>
#include <Jolt/Physics/Constraints/SixDOFConstraint.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/RegisterTypes.h>

#include "../src/jolt_layers.h"

#include <algorithm>
#include <cstdlib>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>

JPH_SUPPRESS_WARNINGS
using namespace JPH;
using namespace gdjolt;
using std::string;

constexpr double massa = 0.75, g = 9.81, largura = 0.069, resolucao = 0.001;

static double Limite(double mu) { return 1 - 1 / std::hypot(1., mu); }

struct Caso {
	string serie = "avulso";
	bool esfera = false;
	double r = 0.085, mu = 1, v = 0.05, cilindro = 0, caixa = 0;
	int sub = 8, vel = 30, pos = 6;
	double tolerancia = -1, folga = -1, epa = 1e-8;
	PhysicsSettings solver;

	void Ajustar() {
		// A folga padrão de 2 cm admite afundamento maior que o degrau.
		solver.mPenetrationSlop = folga < 0 ? 0.0001*r : folga;
		if (tolerancia < 0) tolerancia = 0.00001*r;
	}

	double Inercia() const { return massa*r*r/2; }
	double Teto() const { return 2*massa*g*r; }
	double Tempo() const { return r/v; }
	const char *Forma() const { return esfera ? "esfera" : "cilindro"; }
	string Chave() const {
		std::ostringstream s;
		s << serie << '-' << Forma() << '-' << r << '-' << mu;
		return s.str();
	}
	string Comando(const string &modo) const {
		std::ostringstream s;
		s << std::setprecision(15) << "gdjolt/build/tools/wheel_probe --" << modo
		  << " --shape=" << Forma() << " --radius=" << r << " --mu=" << mu << " --speed=" << v
		  << " --substeps=" << sub << " --vsteps=" << vel << " --psteps=" << pos << " --box=" << caixa;
		s << " --slop=" << solver.mPenetrationSlop << " --tolerance=" << tolerancia << " --epa=" << epa;
		if (!esfera) s << " --convex=" << cilindro;
		return s.str();
	}
	void Campos(std::ostream &s) const {
		s << Chave() << ',' << serie << ',' << Forma() << ',' << r << ',' << mu << ',' << massa << ',';
		if (!esfera) s << largura;
		s << ',' << Inercia() << ',' << g << ',' << v << ',' << v*v/(g*r) << ',' << Tempo()/2 << ',' << Teto()
		  << ',' << sub << ',' << vel << ',' << pos << ',';
		if (!esfera) s << cilindro << ',' << cilindro/r;
		else s << ',';
		s << ',' << caixa << ',' << caixa/r << ',' << solver.mSpeculativeContactDistance << ','
		  << solver.mSpeculativeContactDistance/r << ',' << solver.mPenetrationSlop << ','
		  << solver.mPenetrationSlop/r << ',' << tolerancia << ',' << tolerancia/r << ',' << epa << ',' << resolucao*r << ',';
	}
};

// O callback precede o solver. Só reconstruímos o impulso depois de Update.
struct Contato : ContactListener {
	Vec3 n = Vec3::sZero(), ponto = Vec3::sZero();
	int normais = 0, pontos = 0;
	float profundidade = 0, mu = 0;

	void OnContactAdded(const Body &a, const Body &, const ContactManifold &m, ContactSettings &s) override {
		n = a.IsStatic() ? m.mWorldSpaceNormal : -m.mWorldSpaceNormal;
		ponto = a.IsStatic() ? m.GetWorldSpaceContactPointOn1(0) : m.GetWorldSpaceContactPointOn2(0);
		++normais;
		pontos += m.mRelativeContactPointsOn1.size();
		profundidade = m.mPenetrationDepth;
		mu = s.mCombinedFriction;
	}
	void OnContactPersisted(const Body &a, const Body &b, const ContactManifold &m, ContactSettings &s) override {
		OnContactAdded(a, b, m, s);
	}
};

struct Perfil {
	double ny, nz, penetracao;

	// Distância à caixa interna dilatada por rho. Vale na face, no arco e no topo.
	Perfil(Vec3 p, double h, double r, double rho) {
		double y = std::max(0., p.GetY() - h + rho);
		double z = h == 0 ? 0 : std::min(0., p.GetZ() - rho);
		double d = std::hypot(y, z);
		ny = y/d;
		nz = z/d;
		penetracao = r + rho - d;
	}
};

struct Resultado {
	string bruto = "prazo", motivo;
	double tempo = 0, y = 0, z = 0, vy = 0, vz = 0, pico = 0, contato = 0, geometria = 0;
	double omega = 0, torque = 0, guia = 0, desvio = 0, inicial = 0;
	std::vector<string> amostras;

	void Invalidar(const string &causa) {
		if (motivo.find(causa) == string::npos) motivo += (motivo.empty() ? "" : "|") + causa;
	}
	bool Valido() const { return motivo.empty() && bruto != "prazo"; }
	bool Sobe() const { return bruto == "sobe"; }
};

static Resultado Simular(const Caso &c, double h, int prazo, bool queda, bool registrar) {
	const double r = c.r, rho = c.caixa, eps = resolucao*r;
	const double z0 = h == 0 ? 0 : rho - std::sqrt(2*(r+rho)*h - h*h);
	const float dt = 1.f/(60*c.sub);
	const double peso_dt = massa*g*dt;
	Resultado a;
	TempAllocatorImpl temp(4*1024*1024);
	JobSystemSingleThreaded jobs(cMaxPhysicsJobs);
	BPLayerInterfaceImpl bpl;
	ObjectVsBroadPhaseLayerFilterImpl ovb;
	ObjectLayerPairFilterImpl ovo;
	Contato contato;
	PhysicsSystem sys;
	sys.Init(16, 0, 16, 16, bpl, ovb, ovo);
	sys.SetGravity(Vec3(0, -g, 0));
	PhysicsSettings solver = c.solver;
	solver.mNumVelocitySteps = c.vel;
	solver.mNumPositionSteps = c.pos;
	sys.SetPhysicsSettings(solver);
	sys.SetContactListener(&contato);
	// A tolerância absoluta de colisão do Jolt (0,1 mm) excede ε para r=85 mm.
	// Manter o algoritmo do Jolt e só parametrizar sua precisão de distância.
	sys.SetSimCollideBodyVsBody([&c](const Body &a, const Body &b, Mat44Arg ta, Mat44Arg tb,
			CollideShapeSettings &settings, CollideShapeCollector &coletor, const ShapeFilter &filtro) {
		settings.mCollisionTolerance = c.tolerancia;
		settings.mPenetrationTolerance = c.epa;
		PhysicsSystem::sDefaultSimCollideBodyVsBody(a, b, ta, tb, settings, coletor, filtro);
	});
	auto &bi = sys.GetBodyInterface();
	// A queda livre é o controle sem caixa. No plano, a caixa atravessa z=0.
	if (!queda) {
		auto *base = new BoxShape(Vec3(0.1, r, 3*r), rho);
		BodyCreationSettings b(base, RVec3(0, h-r, h == 0 ? 0 : 3*r), Quat::sIdentity(),
				EMotionType::Static, Layers::NON_MOVING);
		b.mFriction = c.mu;
		b.mRestitution = 0;
		bi.CreateAndAddBody(b, EActivation::DontActivate);
		if (base->GetConvexRadius() != float(rho)) a.Invalidar("caixa");
	}

	RefConst<Shape> forma;
	if (c.esfera) forma = new SphereShape(r);
	else {
		auto *cil = new CylinderShape(largura/2, r, c.cilindro);
		if (cil->GetConvexRadius() != float(c.cilindro) || cil->GetRadius() != float(r)) a.Invalidar("cilindro");
		forma = cil;
	}
	BodyCreationSettings b(forma, RVec3(0, r, z0), Quat::sRotation(Vec3::sAxisZ(), -JPH_PI/2),
			EMotionType::Dynamic, Layers::MOVING);
	b.mAllowedDOFs = EAllowedDOFs::TranslationY | EAllowedDOFs::TranslationZ | EAllowedDOFs::RotationX;
	b.mOverrideMassProperties = EOverrideMassProperties::MassAndInertiaProvided;
	b.mMassPropertiesOverride.mMass = massa;
	b.mMassPropertiesOverride.mInertia = Mat44::sScale(c.Inercia());
	b.mFriction = c.mu;
	b.mLinearDamping = b.mAngularDamping = b.mRestitution = 0;
	b.mAllowSleeping = false;
	Body *roda = bi.CreateBody(b);
	bi.AddBody(roda->GetID(), EActivation::Activate);
	if (std::abs(roda->GetMotionProperties()->GetInverseMass()*massa-1) > 1e-5 ||
			std::abs(roda->GetInverseInertia().GetAxisX().GetX()*c.Inercia()-1) > 1e-5)
		a.Invalidar("massa_inercia");

	using Axis = SixDOFConstraintSettings::EAxis;
	SixDOFConstraintSettings junta; // Todas as translações e rotações livres.
	junta.mPosition1 = junta.mPosition2 = roda->GetPosition();
	junta.mMotorSettings[Axis::RotationX].SetTorqueLimit(c.Teto());
	Ref<SixDOFConstraint> motor = static_cast<SixDOFConstraint *>(junta.Create(Body::sFixedToWorld, *roda));
	sys.AddConstraint(motor);
	motor->SetMotorState(Axis::RotationX, EMotorState::Velocity);

	double apoio = 0;
	for (int i = 0; i*double(dt) < prazo*c.Tempo(); ++i) {
		a.tempo = (i+1)*double(dt);
		const double alvo = c.v/r * std::min(1., 2*a.tempo/c.Tempo());
		motor->SetTargetAngularVelocityCS(Vec3(alvo, 0, 0));
		const Vec3 antes = roda->GetLinearVelocity();
		const Perfil perfil(roda->GetPosition(), h, r, rho);
		contato = Contato();
		if (sys.Update(dt, 1, &temp, &jobs) != EPhysicsUpdateError::None) {
			a.Invalidar("update");
			break;
		}
		const Vec3 depois = roda->GetLinearVelocity();
		a.y = roda->GetPosition().GetY();
		a.z = roda->GetPosition().GetZ();
		a.vy = depois.GetY();
		a.vz = depois.GetZ();
		a.pico = std::max(a.pico, a.vy);
		a.omega = roda->GetAngularVelocity().GetX();
		const double torque = motor->GetTotalLambdaMotorRotation().GetX()/dt;
		const double guia = motor->GetTotalLambdaPosition().Length() + motor->GetTotalLambdaMotorTranslation().Length();
		a.torque = std::max(a.torque, std::abs(torque));
		a.guia = std::max(a.guia, guia);
		if (!std::isfinite(a.y+a.z+a.vy+a.vz+a.omega+torque+guia+contato.n.Length()+contato.profundidade)) {
			a.Invalidar("nao_finito");
			break;
		}
		if (guia > 0) a.Invalidar("guia");
		if (a.torque >= 0.99999*c.Teto()) a.Invalidar("saturacao");

		const double jy = massa*(a.vy-antes.GetY()+g*dt), jz = massa*(a.vz-antes.GetZ());
		const double ny = contato.n.GetY(), nz = contato.n.GetZ();
		const double jn = jy*ny + jz*nz, jt = jz*ny - jy*nz;
		const double residuo = std::abs(jt) - c.mu*jn;
		const double geometrico = std::abs(jz*perfil.ny - jy*perfil.nz) - c.mu*(jy*perfil.ny + jz*perfil.nz);
		const double ruido = std::hypot(jy, jz)/peso_dt;
		const double pen = Perfil(roda->GetPosition(), h, r, rho).penetracao;
		const bool sustentado = contato.normais == 1 && jn > 0.0001*peso_dt;
		if (!queda) {
			a.geometria = std::max(a.geometria, pen);
			a.contato = std::max(a.contato, double(contato.profundidade));
			if (i == 0) {
				a.inicial = perfil.penetracao;
				a.desvio = std::hypot(ny-perfil.ny, nz-perfil.nz);
				if (!contato.normais || std::abs(a.inicial) > eps) a.Invalidar("partida");
				if (rho && a.desvio > 0.01) a.Invalidar("normal_arco");
			}
			if (contato.normais && std::abs(contato.mu-c.mu) > 1e-6) a.Invalidar("mu");
			if (contato.normais > 1) a.Invalidar("normais");
			if (std::max(a.contato, a.geometria) > eps) a.Invalidar("penetracao");
			if (pen < -eps && a.vy > 0) a.Invalidar("salto");
		}

		// Primeiros impulsos, ainda na barreira inicial. Guardar também o
		// controle de queda, que não tem normal nem projeção tangencial.
		if (registrar && i < 8) {
			std::ostringstream s;
			s << std::setprecision(10) << i+1 << ',' << a.tempo << ',' << contato.pontos << ',' << contato.normais << ',';
			if (contato.normais) s << contato.ponto.GetX() << ',' << contato.ponto.GetY() << ',' << contato.ponto.GetZ()
				<< ',' << contato.n.GetX() << ',' << ny << ',' << nz << ',' << contato.profundidade << ',' << contato.mu;
			else s << ",,,,,,,";
			s << ',' << antes.GetY() << ',' << antes.GetZ() << ',' << a.vy << ',' << a.vz << ',' << guia << ',' << torque*dt << ',';
			if (contato.normais) s << jn << ',' << jt << ',' << residuo << ',' << residuo/peso_dt << ','
				<< perfil.ny << ',' << perfil.nz << ',' << geometrico/peso_dt;
			else s << ",,,,,,";
			s << ',' << ruido << ',' << (sustentado && guia == 0 && std::abs(contato.n.GetX()) < 0.01);
			a.amostras.push_back(s.str());
		}

		if (queda) {
			if (ruido > 0.0001 || contato.normais) a.Invalidar("queda");
			if (i == 7) { a.bruto = "queda"; break; }
		} else {
			apoio = sustentado && ny > 0.99 && a.z >= rho+0.1*r && std::abs(a.y-h-r) <= eps ? apoio+dt : 0;
			if (apoio >= 0.1*c.Tempo()) { a.bruto = "sobe"; break; }
			if (a.z <= z0-0.1*r || a.y <= 0.9*r) { a.bruto = "falha"; break; }
		}
	}
	sys.RemoveConstraint(motor);
	return a;
}

struct Saida {
	std::filesystem::path pasta;
	std::ofstream tentativas, limites, contatos;

	bool Abrir(const string &destino) {
		pasta = destino;
		std::error_code erro;
		std::filesystem::create_directories(pasta, erro);
		if (erro) return false;
		tentativas.open(pasta/"tentativas.csv.parcial");
		limites.open(pasta/"limites.csv.parcial");
		contatos.open(pasta/"contatos.csv.parcial");
		const char *config = "caso,serie,forma,r_m,mu,massa_kg,largura_m,Ix_kg_m2,g_m_s2,v_m_s,v2_gr,rampa_s,teto_Nm,"
				"subpassos,vel_iter,pos_iter,cilindro_m,cilindro_r,caixa_m,caixa_r,espec_m,espec_r,slop_m,slop_r,tolerancia_m,tolerancia_r,epa,epsilon_m,";
		tentativas << std::setprecision(15) << config << "id,fase,h_m,h_r,prazo_s,bruto,valida,motivo,tempo_s,"
				"y_m,z_m,vy_m_s,vz_m_s,pico_vy_m_s,pen_contato_m,pen_perfil_m,omega_rad_s,pico_torque_Nm,"
				"guia_Ns,pen_inicial_m,desvio_normal,command\n";
		limites << std::setprecision(15) << config << "tentativas,estado,h_ideal_m,L_m,U_m,L_r,U_r,intervalo_m,"
				"dL_mm,dU_mm,erro_L_pct,erro_U_pct,command\n";
		contatos << "caso,id,passo,t_s,pontos,normais,x_m,y_m,z_m,nx,ny,nz,profundidade_m,mu_combinado,"
				"vy_antes_m_s,vz_antes_m_s,vy_depois_m_s,vz_depois_m_s,guia_Ns,motor_Nms,Jn_Ns,Jt_Ns,"
				"residuo_Ns,residuo_Wdt,ny_perfil,nz_perfil,residuo_perfil_Wdt,J_Wdt,projecao,valida,command\n";
		return tentativas && limites && contatos;
	}

	bool Fechar() {
		tentativas.close();
		limites.close();
		contatos.close();
		if (!tentativas || !limites || !contatos) return false;
		for (string nome : {"tentativas.csv", "limites.csv", "contatos.csv"}) {
			std::error_code erro;
			std::filesystem::rename(pasta/(nome+".parcial"), pasta/nome, erro);
			if (erro) return false;
		}
		return true;
	}
};

struct Ensaio {
	const Caso &c;
	Saida *saida;
	int id = 0;

	Resultado Rodar(double h, const string &fase, bool queda = false, int prazo = 3) {
		++id;
		const bool detalhe = fase != "grade" && fase != "busca";
		Resultado a = Simular(c, h, prazo, queda, detalhe);
		if (saida) {
			std::ostringstream cmd;
			cmd << c.Comando("trial") << " --height=" << std::setprecision(17) << h
				<< " --horizon=" << prazo << (queda ? " --free" : "");
			auto &s = saida->tentativas;
			c.Campos(s);
			s << id << ',' << fase << ',' << h << ',' << h/c.r << ',' << prazo*c.Tempo() << ','
			  << a.bruto << ',' << a.Valido() << ',' << (a.bruto == "prazo" && a.motivo.empty() ? "prazo" : a.motivo)
			  << ',' << a.tempo << ',' << a.y << ',' << a.z << ',' << a.vy << ',' << a.vz << ',' << a.pico
			  << ',' << a.contato << ',' << a.geometria << ',' << a.omega << ',' << a.torque << ',' << a.guia
			  << ',' << a.inicial << ',' << a.desvio << ',' << cmd.str() << '\n';
			for (const auto &linha : a.amostras)
				saida->contatos << c.Chave() << ',' << id << ',' << linha << ',' << a.Valido() << ',' << cmd.str() << '\n';
		} else if (detalhe || !a.Valido()) {
			std::cout << c.Chave() << " h=" << h << " " << a.bruto << " " << a.motivo << " t=" << a.tempo
				<< " y=" << a.y << " z=" << a.z << " vy=" << a.vy << " vz=" << a.vz << " omega=" << a.omega
				<< " torque_max=" << a.torque << " guia=" << a.guia << " pen=" << a.contato
				<< " perfil=" << a.geometria << " desvio_n=" << a.desvio << '\n';
		}
		if (a.bruto == "prazo" && a.motivo.empty() && prazo == 3)
			return Rodar(h, fase, queda, 6);
		return a;
	}
};

struct Faixa {
	double l = -1, u = 2;
	string estado = "ok";

	bool Ok() const { return estado == "ok"; }
	void Registrar(const Ensaio &e) const {
		const Caso &c = e.c;
		if (!e.saida) {
			std::cout << c.Chave() << ' ' << estado;
			if (Ok()) std::cout << " L=" << l*c.r << " U=" << u*c.r;
			std::cout << '\n';
			return;
		}
		auto &s = e.saida->limites;
		c.Campos(s);
		s << e.id << ',' << estado << ',';
		const double ideal = Limite(c.mu);
		if (!c.caixa) s << ideal*c.r;
		// Mesmo sem intervalo, guardar o lado observado nos casos unilaterais.
		bool tem_l = Ok() || estado == "sem_falha";
		bool tem_u = Ok() || estado == "sem_sucesso";
		auto campo = [&](bool tem, double valor) {
			s << ',';
			if (tem) s << valor;
		};
		campo(tem_l, l*c.r);
		campo(tem_u, u*c.r);
		campo(tem_l, l);
		campo(tem_u, u);
		campo(Ok(), (u-l)*c.r);
		campo(tem_l && !c.caixa, 1000*(l-ideal)*c.r);
		campo(tem_u && !c.caixa, 1000*(u-ideal)*c.r);
		campo(tem_l && !c.caixa && ideal > 0, 100*(l/ideal-1));
		campo(tem_u && !c.caixa && ideal > 0, 100*(u/ideal-1));
		s << ',' << c.Comando("bisect") << std::endl;
	}
};

static Faixa Buscar(const Caso &c, Saida *saida) {
	Ensaio e{c, saida};
	Faixa f;
	auto testar = [&](double x, const char *fase) {
		Resultado a = e.Rodar(x*c.r, fase);
		if (!a.Valido()) {
			if (f.Ok()) f.estado = a.motivo.empty() ? "indeterminado" : a.motivo;
		} else if (a.Sobe()) f.l = std::max(f.l, x);
		else f.u = std::min(f.u, x);
		if (f.l >= f.u) f.estado = "inversao";
		return a;
	};
	for (double x : {0.01, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.99}) testar(x, "grade");
	for (double d = 0.005; f.Ok() && (f.l < 0 || f.u > 1); d /= 2) {
		testar(f.l < 0 ? d : 1-d, "grade");
		if (d <= resolucao) break;
	}
	if (f.Ok() && f.l < 0) f.estado = "sem_sucesso";
	if (f.Ok() && f.u > 1) f.estado = "sem_falha";
	for (int i = 0; f.Ok() && f.u-f.l > resolucao && i < 20; ++i)
		testar((f.u+f.l)/2, "busca");
	if (f.Ok() && f.u-f.l > resolucao) f.estado = "resolucao";
	if (f.Ok()) {
		const double l = f.l, u = f.u;
		auto conferir = [&](double x, const char *fase, bool esperado) {
			if (x < 0 || x >= 1) return;
			auto a = testar(x, fase);
			if (a.Valido() && a.Sobe() != esperado) f.estado = "inconsistente";
		};
		conferir(l, "L", true);
		conferir(u, "U", false);
		conferir(l, "rep_L", true);
		conferir(u, "rep_U", false);
		conferir(l-resolucao, "abaixo", true);
		conferir(u+resolucao, "acima", false);
	}
	f.Registrar(e);
	return f;
}

static bool Sanidade(Saida *saida) {
	auto exigencia = [](double x) { return std::sqrt(2*x-x*x)/(1-x); };
	if (Limite(0) != 0 || std::abs(Limite(1)-(1-1/std::sqrt(2.))) > 1e-14 ||
			std::abs(exigencia(0.1)-std::sqrt(19.)/9) > 1e-14 ||
			std::abs(exigencia(0.5)-std::sqrt(3.)) > 1e-14) return false;
	bool ok = true;
	for (bool esfera : {false, true}) {
		Caso c;
		c.esfera = esfera;
		c.serie = "controle";
		c.Ajustar();
		Ensaio e{c, saida};
		for (double x : {0., 0.1, 0.5, 0.25, -1.}) {
			c.mu = x == 0.25 || x < 0 ? 0 : 1;
			auto a = e.Rodar(std::max(x, 0.)*c.r, "controle", x < 0);
			if (!a.Valido() || a.Sobe() != (x == 0 || x == 0.1) || (x == 0 && a.z <= 0)) {
				std::cerr << "Controle reprovado " << c.Forma() << " h/r=" << x << ' ' << a.bruto << " " << a.motivo << '\n';
				ok = false;
			}
		}
	}
	return ok;
}

static bool Varrer(Saida &saida) {
	if (!Sanidade(&saida)) return false;
	for (bool esfera : {false, true}) for (double r : {0.085, 0.300, 0.347}) {
		for (double mu : {0., 0.3, 0.4, 0.6, 0.8, 1., 1.2}) {
			Caso c;
			c.serie = "base";
			c.esfera = esfera;
			c.mu = mu;
			c.r = r;
			c.Ajustar();
			const Faixa base = Buscar(c, &saida);
			if (mu == 0) continue;
			Caso fino = c;
			fino.serie = "fino";
			fino.sub = 16;
			fino.vel = 60;
			fino.pos = 12;
			fino.v = 0.025;
			const Faixa ref = Buscar(fino, &saida);
			// Estender o contraste quando a diferença superar a resolução
			// ou quando não foi possível fechar a fronteira.
			auto diverge = [&](Faixa f) {
				return !f.Ok() || f.l > Limite(mu)+resolucao || f.u < Limite(mu)-resolucao;
			};
			if (mu != 0.4 && mu != 1 && !diverge(base) && !diverge(ref) && std::abs(base.l-ref.l) <= resolucao)
				continue;
			auto variar = [&](string nome, auto campo, auto valor) {
				Caso alt = c;
				alt.serie = nome;
				alt.*campo = valor;
				Buscar(alt, &saida);
			};
			variar("sub4", &Caso::sub, 4);
			variar("sub16", &Caso::sub, 16);
			variar("vel10", &Caso::vel, 10);
			variar("vel60", &Caso::vel, 60);
			variar("pos2", &Caso::pos, 2);
			variar("pos12", &Caso::pos, 12);
			variar("rapido", &Caso::v, 0.1);
			variar("lento", &Caso::v, 0.025);
			if (!esfera) variar("borda", &Caso::cilindro, 0.005);
			variar("arco", &Caso::caixa, 0.005);
		}
		std::cerr << "Concluído r=" << r << (esfera ? " esfera" : " cilindro") << '\n';
	}
	return true;
}

static bool Opcoes(int argc, char **argv, Caso &c, string &modo, string &pasta,
		double &h, int &prazo, bool &queda) {
	if (argc < 2) return false;
	modo = argv[1];
	if (modo != "--trial" && modo != "--bisect" && modo != "--sanity" && modo != "--sweep") return false;
	bool convex = false;
	for (int i = 2; i < argc; ++i) {
		string arg = argv[i];
		if (arg == "--free" && modo == "--trial") { queda = true; continue; }
		auto sep = arg.find('=');
		if (sep == string::npos || sep+1 == arg.size()) return false;
		string nome = arg.substr(0, sep), valor = arg.substr(sep+1);
		if (nome == "--out") { pasta = valor; continue; }
		if (modo == "--sanity" || modo == "--sweep") return false;
		if (nome == "--shape") {
			if (valor != "esfera" && valor != "cilindro") return false;
			c.esfera = valor == "esfera";
			continue;
		}
		char *fim;
		double n = std::strtod(valor.c_str(), &fim);
		if (*fim || !std::isfinite(n)) return false;
		if (nome == "--radius") c.r = n;
		else if (nome == "--mu") c.mu = n;
		else if (nome == "--speed") c.v = n;
		else if (nome == "--height" && modo == "--trial") h = n;
		else if (nome == "--convex") { convex = true; c.cilindro = n; }
		else if (nome == "--epa" && n > 0 && n < 1) c.epa = n;
		else if (nome == "--tolerance" && n > 0 && n < 1) c.tolerancia = n;
		else if (nome == "--slop" && n >= 0 && n < 1) c.folga = n;
		else if (nome == "--box") c.caixa = n;
		else if (n < 1 || n > 1024 || std::floor(n) != n) return false;
		else if (nome == "--substeps") c.sub = int(n);
		else if (nome == "--vsteps") c.vel = int(n);
		else if (nome == "--psteps") c.pos = int(n);
		else if (nome == "--horizon" && modo == "--trial" && (n == 3 || n == 6)) prazo = int(n);
		else return false;
	}
	return (modo != "--trial" || (h >= 0 && h < c.r && (!queda || h == 0)))
		&& (modo != "--sweep" || !pasta.empty()) && c.r >= 0.001 && c.r <= 1 && c.v >= 0.0001 && c.v <= 10
		&& c.mu >= 0 && c.mu <= 100 && c.vel >= 2 && c.caixa >= 0 && c.caixa < std::min(0.1, c.r)
		&& !(convex && c.esfera) && c.cilindro >= 0 && c.cilindro < std::min(c.r, largura/2);
}

int main(int argc, char **argv) {
	Caso c;
	string modo, pasta;
	double h = -1;
	int prazo = 3;
	bool queda = false;
	if (!Opcoes(argc, argv, c, modo, pasta, h, prazo, queda)) {
		std::cerr << "Uso: wheel_probe --sanity | --sweep --out=DIR | --trial --height=H | --bisect\n"
			"Opções: --shape=cilindro|esfera --radius=R --mu=M --speed=V --substeps=N --vsteps=N --psteps=N "
			"--box=B --convex=C (só cilindro) --out=DIR\n";
		return 2;
	}
	c.Ajustar();
	if (!VerifyJoltVersionID()) {
		std::cerr << "ABI do Jolt incompatível. Confira JOLT_ROOT.\n";
		return 1;
	}
	RegisterDefaultAllocator();
	Factory::sInstance = new Factory();
	RegisterTypes();
	Saida arquivos;
	Saida *saida = pasta.empty() ? nullptr : &arquivos;
	bool ok = true;
	if (saida && !saida->Abrir(pasta)) {
		std::cerr << "Erro ao abrir CSV em " << pasta << '\n';
		ok = false;
	} else if (modo == "--sanity") ok = Sanidade(saida);
	else if (modo == "--sweep") ok = Varrer(arquivos);
	else if (modo == "--bisect") Buscar(c, saida);
	else Ensaio{c, saida}.Rodar(h, "avulso", queda, prazo);
	if (saida && ok && !saida->Fechar()) {
		std::cerr << "Erro ao concluir CSV em " << pasta << '\n';
		ok = false;
	}
	UnregisterTypes();
	delete Factory::sInstance;
	Factory::sInstance = nullptr;
	return ok ? 0 : 1;
}
