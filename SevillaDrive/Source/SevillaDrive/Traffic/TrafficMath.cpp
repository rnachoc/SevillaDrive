#include "Traffic/TrafficMath.h"

namespace
{
	constexpr float Acceleration = 190.0f;
	constexpr float Comfort = 260.0f;
	constexpr float Headway = 1.25f;
	constexpr float OffsetSeconds = 7.0f;

	/** Segundos desde que se puso en verde esta fase. */
	float PhaseClock(int32 Controller, int32 Phases, int32 Phase, double Time)
	{
		const float Cycle = TrafficMath::CycleSeconds(Phases);
		const float Turn = TrafficMath::GreenSeconds + TrafficMath::AmberSeconds + TrafficMath::ClearSeconds;
		const double Clock = FMath::Fmod(Time + Controller * OffsetSeconds - Phase * Turn, static_cast<double>(Cycle));
		return static_cast<float>(Clock < 0.0 ? Clock + Cycle : Clock);
	}
}

float TrafficMath::Follow(float Speed, float Desired, float Gap, float LeaderSpeed, float Rest)
{
	const float Free = 1.0f - FMath::Pow(Speed / FMath::Max(Desired, 1.0f), 4.0f);
	const float Wanted = Rest + FMath::Max(0.0f, Speed * Headway + Speed * (Speed - LeaderSpeed) / (2.0f * FMath::Sqrt(Acceleration * Comfort)));
	const float Tight = Wanted / FMath::Max(Gap, 1.0f);
	return FMath::Clamp(Acceleration * (Free - Tight * Tight), -MaxBraking, Acceleration);
}

float TrafficMath::BrakingToStop(float Speed, float Gap)
{
	return Speed * Speed / (2.0f * FMath::Max(Gap, 1.0f));
}

float TrafficMath::SpeedBefore(float Limit, float Distance)
{
	return FMath::Sqrt(Limit * Limit + 2.0f * Comfort * 0.7f * FMath::Max(Distance, 0.0f));
}

float TrafficMath::CycleSeconds(int32 Phases)
{
	const float Turn = GreenSeconds + AmberSeconds + ClearSeconds;
	return Phases > 1 ? Phases * Turn : Turn + WalkSeconds;
}

ESignal TrafficMath::Signal(int32 Controller, int32 Phases, int32 Phase, double Time)
{
	const float Clock = PhaseClock(Controller, Phases, Phase, Time);
	return Clock < GreenSeconds ? ESignal::Green : Clock < GreenSeconds + AmberSeconds ? ESignal::Amber : ESignal::Red;
}

float TrafficMath::PassLeft(int32 Controller, int32 Phases, int32 Phase, double Time)
{
	return FMath::Max(0.0f, GreenSeconds + AmberSeconds - PhaseClock(Controller, Phases, Phase, Time));
}

float TrafficMath::RedLeft(int32 Controller, int32 Phases, int32 Phase, double Time)
{
	return Signal(Controller, Phases, Phase, Time) == ESignal::Red ? CycleSeconds(Phases) - PhaseClock(Controller, Phases, Phase, Time) : 0.0f;
}

bool TrafficMath::Overlap(const FFlatBox& A, const FFlatBox& B)
{
	const auto Reach = [](const FFlatBox& Box, const FVector2D& Axis)
	{
		const FVector2D Side(-Box.Forward.Y, Box.Forward.X);
		return Box.Half.X * FMath::Abs(Box.Forward | Axis) + Box.Half.Y * FMath::Abs(Side | Axis);
	};
	// Dos rectángulos no se tocan si hay un eje de uno de ellos que los separa.
	for (const FVector2D& Axis : {A.Forward, FVector2D(-A.Forward.Y, A.Forward.X), B.Forward, FVector2D(-B.Forward.Y, B.Forward.X)})
	{
		if (FMath::Abs((B.Center - A.Center) | Axis) > Reach(A, Axis) + Reach(B, Axis))
		{
			return false;
		}
	}
	return true;
}
