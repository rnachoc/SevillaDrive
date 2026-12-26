#pragma once

#include "CoreMinimal.h"

/** Lógica pura del coche: sin estado ni mundo, para poder probarla sin abrir un mapa. */
namespace VehicleMath
{
	struct FShiftSettings
	{
		float UpshiftRPM = 8700.0f;
		float CruiseUpshiftRPM = 5500.0f;
		float DownshiftRPM = 3000.0f;
		float KickdownRPM = 6000.0f;
		float KickdownThrottle = 0.9f;
		float MaxRPMAfterDownshift = 8200.0f;
	};

	struct FWingSettings
	{
		float DeploySpeedKmh = 80.0f;
		float LowDragSpeedKmh = 180.0f;
		float BrakeThreshold = 0.3f;
		float FullThrottle = 0.95f;
		float StraightSteering = 0.05f;
	};

	/** El gas se recorta de forma lineal entre cada valor Start y su valor Cut. */
	struct FTractionSettings
	{
		float MinSpeedKmh = 15.0f;
		float StartSlipAngleDeg = 2.5f;
		float CutSlipAngleDeg = 7.0f;
		float StartWheelspinMs = 1.0f;
		float CutWheelspinMs = 5.0f;
	};

	enum class EWingMode : uint8
	{
		LowDrag,
		Downforce,
		AirBrake
	};

	/** Interpola una curva de puntos (x, y) ordenada por x. Fuera de rango usa el extremo. */
	float SampleCurve(TConstArrayView<FVector2D> Curve, float X);

	/** Potencia en CV a partir de par (Nm) y rpm. */
	float HorsepowerAt(float TorqueNm, float RPM);

	/** Rpm del motor para una velocidad y una marcha, sin deslizamiento. */
	float EngineRPMAtSpeed(float SpeedMs, float GearRatio, float FinalRatio, float WheelRadiusM);

	/**
	 * Marcha adelante que corresponde ahora mismo, contando desde 1.
	 * RoadRPM son las rpm que marcaría el motor por la velocidad real, sin contar el patinaje.
	 */
	int32 DecideGear(int32 CurrentGear, float RoadRPM, float Throttle, TConstArrayView<float> GearRatios, const FShiftSettings& Settings);

	/** Rpm tras bajar una marcha. Devuelve 0 si no hay marcha inferior. */
	float RPMAfterDownshift(int32 CurrentGear, float RoadRPM, TConstArrayView<float> GearRatios);

	/** Fuerza aerodinámica en N para un área efectiva (coeficiente por superficie, m²). */
	float AeroForce(float SpeedMs, float EffectiveAreaM2);

	EWingMode DecideWingMode(float SpeedKmh, float Throttle, float Brake, float Steering, const FWingSettings& Settings);

	/**
	 * Ángulo del eje trasero en grados. Contrario al delantero a baja velocidad (agilidad)
	 * y en el mismo sentido a alta (estabilidad), con transición lineal entre ambas.
	 */
	float RearSteerAngle(float SteeringInput, float SpeedKmh, float MaxAngleDeg, float OppositeBelowKmh, float SameAboveKmh);

	/** Gas máximo (0..1) que permite el control de tracción según la deriva del coche y el patinaje de las ruedas motrices. */
	float TractionThrottleLimit(float SpeedKmh, float SlipAngleDeg, float WheelspinMs, const FTractionSettings& Settings);

	/** Posición longitudinal del centro de masas para un reparto de peso delantero (0..1). */
	float CenterOfMassX(float FrontAxleX, float RearAxleX, float FrontWeightFraction);
}
