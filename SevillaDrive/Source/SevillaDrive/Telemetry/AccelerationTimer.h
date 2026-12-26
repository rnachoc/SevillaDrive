#pragma once

#include "CoreMinimal.h"

/** Cronometra 0–100 km/h y mide la frenada de 100 a 0. Interpola entre fotogramas. */
class SEVILLADRIVE_API FAccelerationTimer
{
public:
	/** DistanceM es la distancia total recorrida. */
	void Update(double TimeSeconds, float SpeedKmh, double DistanceM, bool bBraking);

	const TOptional<float>& GetZeroToHundredSeconds() const { return ZeroToHundredSeconds; }
	const TOptional<float>& GetBrakingDistanceM() const { return BrakingDistanceM; }

private:
	void UpdateLaunch(double TimeSeconds, float SpeedKmh);
	void UpdateBraking(float SpeedKmh, double DistanceM, bool bBraking);

	TOptional<float> ZeroToHundredSeconds;
	TOptional<float> BrakingDistanceM;
	TOptional<double> LaunchTime;
	TOptional<double> BrakingStartM;
	double PreviousTime = 0.0;
	double PreviousDistanceM = 0.0;
	float PreviousSpeedKmh = 0.0f;
};
