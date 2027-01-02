#pragma once

#include "CoreMinimal.h"

enum class ESignal : uint8
{
	Red,
	Amber,
	Green
};

/** Cuentas del tráfico, sin estado. Centímetros y segundos. */
namespace TrafficMath
{
	inline constexpr float GreenSeconds = 17.0f;
	inline constexpr float AmberSeconds = 3.0f;
	inline constexpr float ClearSeconds = 2.0f;
	/** Rojo de los cruces en los que solo pasan peatones. */
	inline constexpr float WalkSeconds = 21.0f;
	inline constexpr float MaxBraking = 850.0f;

	/** Rectángulo en planta: centro, dirección de su largo (unitaria) y medios largo y ancho. */
	struct FFlatBox
	{
		FVector2D Center;
		FVector2D Forward;
		FVector2D Half;
	};

	SEVILLADRIVE_API bool Overlap(const FFlatBox& A, const FFlatBox& B);

	/** Aceleración para seguir a quien va delante (modelo IDM). `Gap` es el hueco libre y `Rest`, el que se deja parado. */
	SEVILLADRIVE_API float Follow(float Speed, float Desired, float Gap, float LeaderSpeed, float Rest);

	/** Deceleración que hace falta para parar en `Gap`. */
	SEVILLADRIVE_API float BrakingToStop(float Speed, float Gap);

	/** Velocidad con la que se puede llegar a un punto a `Distance` donde el límite es `Limit`. */
	SEVILLADRIVE_API float SpeedBefore(float Limit, float Distance);

	SEVILLADRIVE_API float CycleSeconds(int32 Phases);

	/** Luz de una fase. Cada cruce empieza su ciclo desfasado del anterior. */
	SEVILLADRIVE_API ESignal Signal(int32 Controller, int32 Phases, int32 Phase, double Time);

	/** Segundos que faltan para el rojo; cero si ya está en rojo. */
	SEVILLADRIVE_API float PassLeft(int32 Controller, int32 Phases, int32 Phase, double Time);

	/** Segundos que le quedan de rojo; cero si no está en rojo. */
	SEVILLADRIVE_API float RedLeft(int32 Controller, int32 Phases, int32 Phase, double Time);
}
