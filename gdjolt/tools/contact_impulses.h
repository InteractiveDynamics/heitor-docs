#ifndef GDJOLT_CONTACT_IMPULSES_H
#define GDJOLT_CONTACT_IMPULSES_H

// Os impulsos de contato que o Jolt resolveu no último Update.
//
// O ContactListener só conhece o contato ANTES da solução; os impulsos já
// resolvidos ficam no cache de contatos, que a API pública só expõe pelo
// PhysicsSystem::SaveState. Este leitor percorre esse estado.
//
// O formato é interno do Jolt (ContactConstraintManager.cpp, ManifoldCache::
// SaveState), então nada aqui é presumido em silêncio: se sobrar ou faltar um
// byte, o programa aborta. E quem valida os sinais é o balanço de forças, que
// soma estes impulsos com os das juntas e compara com a variação da velocidade.

#include <Jolt/Jolt.h>

#include <Jolt/Physics/Body/BodyPair.h>
#include <Jolt/Physics/Collision/Shape/SubShapeIDPair.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/Physics/StateRecorder.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace gdjolt {

/// Um par de formas em contato. A normal está no espaço do corpo 2 e aponta do
/// corpo 1 para o 2; os impulsos agem no corpo 2 (o corpo 1 leva o oposto).
struct ContactImpulse {
	JPH::BodyID body1, body2;
	JPH::Vec3 normal_in_2;
	float normal_impulse = 0.0f; ///< soma dos pontos (N·s)
	float friction[2] = {};		 ///< nas duas tangentes da normal (N·s)

	/// Impulso normal e de atrito sobre o corpo 2, no mundo. `rotation2` é a
	/// rotação do corpo 2 no INÍCIO do sub-passo, quando o Jolt montou o contato.
	void Resolve(JPH::QuatArg rotation2, JPH::Vec3 &out_normal, JPH::Vec3 &out_n, JPH::Vec3 &out_t) const {
		out_normal = (rotation2 * normal_in_2).Normalized();
		const JPH::Vec3 t1 = out_normal.GetNormalizedPerpendicular();
		const JPH::Vec3 t2 = out_normal.Cross(t1);
		out_n = normal_impulse * out_normal;
		out_t = friction[0] * t1 + friction[1] * t2;
	}
};

/// Guarda em memória o que o SaveState escreve e lê de volta, conferindo o tamanho.
class ContactImpulseReader final : public JPH::StateRecorder {
public:
	void WriteBytes(const void *data, size_t n) override {
		const auto *p = static_cast<const JPH::uint8 *>(data);
		mBytes.insert(mBytes.end(), p, p + n);
	}
	void ReadBytes(void *out, size_t n) override {
		if (n > mBytes.size() - mPos) {
			Fail("faltam bytes");
		}
		std::memcpy(out, mBytes.data() + mPos, n);
		mPos += n;
	}
	bool IsEOF() const override { return mPos >= mBytes.size(); }
	bool IsFailed() const override { return false; }

	const std::vector<ContactImpulse> &Capture(const JPH::PhysicsSystem &sys) {
		mBytes.clear();
		mPos = 0;
		mContacts.clear();
		sys.SaveState(*this, JPH::EStateRecorderState::Contacts);

		if (Next<JPH::EStateRecorderState>() != JPH::EStateRecorderState::Contacts) {
			Fail("cabeçalho inesperado");
		}
		const JPH::uint32 pairs = Next<JPH::uint32>();
		for (JPH::uint32 p = 0; p < pairs; ++p) {
			const JPH::BodyPair key = Next<JPH::BodyPair>();
			Skip<JPH::Float3>(); // posição relativa guardada
			Skip<JPH::Float3>(); // rotação relativa guardada
			const JPH::uint32 manifolds = Next<JPH::uint32>();
			for (JPH::uint32 m = 0; m < manifolds; ++m) {
				const JPH::SubShapeIDPair ids = Next<JPH::SubShapeIDPair>();
				const bool same = (ids.GetBody1ID() == key.mBodyA && ids.GetBody2ID() == key.mBodyB)
						|| (ids.GetBody1ID() == key.mBodyB && ids.GetBody2ID() == key.mBodyA);
				if (!same) {
					Fail("contato não pertence ao par de corpos");
				}
				const JPH::uint16 points = Next<JPH::uint16>();
				ContactImpulse c;
				c.body1 = ids.GetBody1ID();
				c.body2 = ids.GetBody2ID();
				const JPH::Float3 n = Next<JPH::Float3>();
				c.normal_in_2 = JPH::Vec3(n);
				c.friction[0] = Next<float>();
				c.friction[1] = Next<float>();
				Skip<float>(); // atrito de torção em torno da normal: não é força
				for (JPH::uint16 i = 0; i < points; ++i) {
					Skip<JPH::Float3>();
					Skip<JPH::Float3>();
					c.normal_impulse += Next<float>();
				}
				mContacts.push_back(c);
			}
		}
		if (Next<JPH::uint32>() != 0) {
			Fail("há contato contínuo (CCD), que não guarda impulso");
		}
		if (!IsEOF()) {
			Fail("sobraram bytes");
		}
		return mContacts;
	}

private:
	std::vector<JPH::uint8> mBytes;
	size_t mPos = 0;
	std::vector<ContactImpulse> mContacts;

	template <class T>
	T Next() {
		T v;
		ReadBytes(&v, sizeof(T));
		return v;
	}

	template <class T>
	void Skip() {
		T v;
		ReadBytes(&v, sizeof(T));
	}

	[[noreturn]] static void Fail(const char *why) {
		std::fprintf(stderr, "contact_impulses: estado de contatos com formato inesperado (%s)\n", why);
		std::exit(3);
	}
};

} // namespace gdjolt

#endif // GDJOLT_CONTACT_IMPULSES_H
