#include "Vehicle/VehicleMath.h"

namespace
{
	constexpr float AirDensity = 1.2f;
	constexpr float WattsPerMetricHorsepower = 735.49875f;
	constexpr float RadPerSecToRPM = 60.0f / UE_TWO_PI;
	constexpr float CoastingThrottle = 0.05f;
}

float VehicleMath::SampleCurve(TConstArrayView<FVector2D> Curve, float X)
{
	if (Curve.IsEmpty())
	{
		return 0.0f;
	}

	for (int32 Index = 1; Index < Curve.Num(); ++Index)
	{
		if (X < Curve[Index].X)
		{
			return static_cast<float>(FMath::GetMappedRangeValueClamped(
				FVector2D(Curve[Index - 1].X, Curve[Index].X),
				FVector2D(Curve[Index - 1].Y, Curve[Index].Y),
				static_cast<double>(X)));
		}
	}
	return static_cast<float>(Curve.Last().Y);
}

float VehicleMath::HorsepowerAt(float TorqueNm, float RPM)
{
	return TorqueNm * RPM / RadPerSecToRPM / WattsPerMetricHorsepower;
}

float VehicleMath::EngineRPMAtSpeed(float SpeedMs, float GearRatio, float FinalRatio, float WheelRadiusM)
{
	return WheelRadiusM > 0.0f ? SpeedMs / WheelRadiusM * RadPerSecToRPM * GearRatio * FinalRatio : 0.0f;
}

float VehicleMath::RPMAfterDownshift(int32 CurrentGear, float RoadRPM, TConstArrayView<float> GearRatios)
{
	if (CurrentGear <= 1 || CurrentGear > GearRatios.Num())
	{
		return 0.0f;
	}
	return RoadRPM * GearRatios[CurrentGear - 2] / GearRatios[CurrentGear - 1];
}

int32 VehicleMath::DecideGear(int32 CurrentGear, float RoadRPM, float Throttle, TConstArrayView<float> GearRatios, const FShiftSettings& Settings)
{
	if (CurrentGear < 1 || CurrentGear > GearRatios.Num())
	{
		return CurrentGear;
	}

	const bool bOnThrottle = Throttle > CoastingThrottle;
	const float UpshiftRPM = bOnThrottle ? FMath::Lerp(Settings.CruiseUpshiftRPM, Settings.UpshiftRPM, FMath::Min(Throttle / Settings.KickdownThrottle, 1.0f)) : Settings.UpshiftRPM;
	if (RoadRPM >= UpshiftRPM)
	{
		return FMath::Min(CurrentGear + 1, GearRatios.Num());
	}

	const bool bKickdown = Throttle >= Settings.KickdownThrottle && RoadRPM < Settings.KickdownRPM;
	const bool bWantsDownshift = CurrentGear > 1 && (RoadRPM < Settings.DownshiftRPM || bKickdown);
	if (bWantsDownshift && RPMAfterDownshift(CurrentGear, RoadRPM, GearRatios) <= Settings.MaxRPMAfterDownshift)
	{
		return CurrentGear - 1;
	}
	return CurrentGear;
}

float VehicleMath::AeroForce(float SpeedMs, float EffectiveAreaM2)
{
	return 0.5f * AirDensity * EffectiveAreaM2 * SpeedMs * SpeedMs;
}

VehicleMath::EWingMode VehicleMath::DecideWingMode(float SpeedKmh, float Throttle, float Brake, float Steering, const FWingSettings& Settings)
{
	if (Brake >= Settings.BrakeThreshold && SpeedKmh >= Settings.DeploySpeedKmh)
	{
		return EWingMode::AirBrake;
	}
	if (SpeedKmh >= Settings.LowDragSpeedKmh && Throttle >= Settings.FullThrottle && FMath::Abs(Steering) <= Settings.StraightSteering)
	{
		return EWingMode::LowDrag;
	}
	return EWingMode::Downforce;
}

float VehicleMath::RearSteerAngle(float SteeringInput, float SpeedKmh, float MaxAngleDeg, float OppositeBelowKmh, float SameAboveKmh)
{
	const float Phase = FMath::GetMappedRangeValueClamped(FVector2f(OppositeBelowKmh, SameAboveKmh), FVector2f(-1.0f, 1.0f), SpeedKmh);
	return SteeringInput * MaxAngleDeg * Phase;
}

float VehicleMath::TractionThrottleLimit(float SpeedKmh, float SlipAngleDeg, float WheelspinMs, const FTractionSettings& Settings)
{
	const FVector2f FullToNone(1.0f, 0.0f);
	const float WheelspinLimit = FMath::GetMappedRangeValueClamped(FVector2f(Settings.StartWheelspinMs, Settings.CutWheelspinMs), FullToNone, WheelspinMs);
	if (SpeedKmh < Settings.MinSpeedKmh)
	{
		return WheelspinLimit;
	}
	const float SlipAngleLimit = FMath::GetMappedRangeValueClamped(FVector2f(Settings.StartSlipAngleDeg, Settings.CutSlipAngleDeg), FullToNone, FMath::Abs(SlipAngleDeg));
	return FMath::Min(WheelspinLimit, SlipAngleLimit);
}

float VehicleMath::CenterOfMassX(float FrontAxleX, float RearAxleX, float FrontWeightFraction)
{
	return FMath::Lerp(RearAxleX, FrontAxleX, FrontWeightFraction);
}
