#pragma once

#include "CoreMinimal.h"

class ASportsCarPawn;

/** Estado del coche en un instante, en unidades de conducción. */
struct FDrivingSample
{
	double Time = 0.0;
	double DistanceM = 0.0;
	FVector2D PositionM = FVector2D::ZeroVector;
	float HeightM = 0.0f;
	float YawDeg = 0.0f;
	float SpeedKmh = 0.0f;
	/** Ángulo entre el morro y la trayectoria. Positivo si el coche se desplaza hacia su derecha. */
	float SlipAngleDeg = 0.0f;
	float RollDeg = 0.0f;
	float PitchDeg = 0.0f;
	int32 WheelsOnGround = 0;
};

/** Una prueba conducida por un piloto automático, con las mismas entradas que un jugador. */
class IDrivingScenario
{
public:
	virtual ~IDrivingScenario() = default;

	/** Devuelve true cuando la prueba ha terminado. */
	virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) = 0;

	virtual void Report(TMap<FString, double>& OutMetrics) const = 0;
};

/** Pruebas: launch, straight, topspeed, slalom, slide, traction, cruise, lap. Devuelve null si el nombre no existe. */
TUniquePtr<IDrivingScenario> MakeDrivingScenario(const FString& Name, float DurationSeconds);
