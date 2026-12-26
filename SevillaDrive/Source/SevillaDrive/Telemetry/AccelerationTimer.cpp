#include "Telemetry/AccelerationTimer.h"

namespace
{
	constexpr float StoppedKmh = 0.5f;
	constexpr float TargetKmh = 100.0f;

	double CrossingPoint(float SpeedBefore, float SpeedNow, float Threshold, double ValueBefore, double ValueNow)
	{
		const float Change = SpeedNow - SpeedBefore;
		const double Alpha = FMath::IsNearlyZero(Change) ? 1.0 : static_cast<double>((Threshold - SpeedBefore) / Change);
		return FMath::Lerp(ValueBefore, ValueNow, FMath::Clamp(Alpha, 0.0, 1.0));
	}
}

void FAccelerationTimer::Update(double TimeSeconds, float SpeedKmh, double DistanceM, bool bBraking)
{
	UpdateLaunch(TimeSeconds, SpeedKmh);
	UpdateBraking(SpeedKmh, DistanceM, bBraking);

	PreviousTime = TimeSeconds;
	PreviousDistanceM = DistanceM;
	PreviousSpeedKmh = SpeedKmh;
}

void FAccelerationTimer::UpdateLaunch(double TimeSeconds, float SpeedKmh)
{
	if (SpeedKmh <= StoppedKmh)
	{
		LaunchTime = TimeSeconds;
		return;
	}
	if (LaunchTime.IsSet() && SpeedKmh >= TargetKmh)
	{
		const double Arrival = CrossingPoint(PreviousSpeedKmh, SpeedKmh, TargetKmh, PreviousTime, TimeSeconds);
		ZeroToHundredSeconds = static_cast<float>(Arrival - LaunchTime.GetValue());
		LaunchTime.Reset();
	}
}

void FAccelerationTimer::UpdateBraking(float SpeedKmh, double DistanceM, bool bBraking)
{
	if (BrakingStartM.IsSet() && SpeedKmh <= StoppedKmh)
	{
		BrakingDistanceM = static_cast<float>(DistanceM - BrakingStartM.GetValue());
		BrakingStartM.Reset();
		return;
	}
	if (!bBraking)
	{
		BrakingStartM.Reset();
		return;
	}
	if (PreviousSpeedKmh > TargetKmh && SpeedKmh <= TargetKmh)
	{
		BrakingStartM = CrossingPoint(PreviousSpeedKmh, SpeedKmh, TargetKmh, PreviousDistanceM, DistanceM);
	}
}
