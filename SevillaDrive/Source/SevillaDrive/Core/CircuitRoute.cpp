#include "Core/CircuitRoute.h"

namespace
{
	constexpr int32 SearchPoints = 12;
	constexpr int32 CurveSpacing = 2;
	constexpr double LateralMs2 = 3.5;
	constexpr double BrakingMs2 = 3.0;
	constexpr double MinCornerKmh = 14.0;
	constexpr double KmhToMs = 1.0 / 3.6;

	const FVector2D& At(TConstArrayView<FVector2D> Points, int32 Index)
	{
		const int32 Wrapped = Index % Points.Num();
		return Points[Wrapped < 0 ? Wrapped + Points.Num() : Wrapped];
	}

	double CornerSpeedMs(TConstArrayView<FVector2D> Points, int32 Index)
	{
		const FVector2D In = At(Points, Index) - At(Points, Index - CurveSpacing);
		const FVector2D Out = At(Points, Index + CurveSpacing) - At(Points, Index);
		const double Turn = FMath::Abs(FMath::Atan2(FVector2D::CrossProduct(In, Out), FVector2D::DotProduct(In, Out)));
		const double Radius = 0.5 * (In.Size() + Out.Size()) / FMath::Max(Turn, UE_KINDA_SMALL_NUMBER);
		return FMath::Max(FMath::Sqrt(LateralMs2 * Radius), MinCornerKmh * KmhToMs);
	}
}

int32 CircuitMath::Advance(TConstArrayView<FVector2D> Points, int32 Index, const FVector2D& Position)
{
	int32 Best = Index;
	for (int32 Candidate = Index + 1; Candidate <= Index + SearchPoints; ++Candidate)
	{
		if (FVector2D::DistSquared(At(Points, Candidate), Position) < FVector2D::DistSquared(At(Points, Best), Position))
		{
			Best = Candidate;
		}
	}
	return Best;
}

double CircuitMath::DistanceToRoute(TConstArrayView<FVector2D> Points, int32 Index, const FVector2D& Position)
{
	double Distance = TNumericLimits<double>::Max();
	for (int32 Start = Index - 1; Start <= Index; ++Start)
	{
		const FVector2D Closest = FMath::ClosestPointOnSegment2D(Position, At(Points, Start), At(Points, Start + 1));
		Distance = FMath::Min(Distance, FVector2D::Distance(Position, Closest));
	}
	return Distance;
}

FVector2D CircuitMath::PointAhead(TConstArrayView<FVector2D> Points, int32 Index, double DistanceM)
{
	double Remaining = DistanceM;
	for (int32 Step = 0; Step < Points.Num(); ++Step)
	{
		const FVector2D& From = At(Points, Index + Step);
		const FVector2D& To = At(Points, Index + Step + 1);
		const double Length = FVector2D::Distance(From, To);
		if (Remaining <= Length)
		{
			return FMath::Lerp(From, To, Remaining / FMath::Max(Length, UE_KINDA_SMALL_NUMBER));
		}
		Remaining -= Length;
	}
	return At(Points, Index);
}

float CircuitMath::SafeSpeedKmh(TConstArrayView<FVector2D> Points, int32 Index, float MaxKmh)
{
	const double MaxMs = MaxKmh * KmhToMs;
	const double StoppingM = MaxMs * MaxMs / (2.0 * BrakingMs2);
	double Speed = MaxMs;
	double Distance = 0.0;
	for (int32 Step = 0; Step < Points.Num() && Distance <= StoppingM; ++Step)
	{
		Speed = FMath::Min(Speed, FMath::Sqrt(FMath::Square(CornerSpeedMs(Points, Index + Step)) + 2.0 * BrakingMs2 * Distance));
		Distance += FVector2D::Distance(At(Points, Index + Step), At(Points, Index + Step + 1));
	}
	return static_cast<float>(Speed / KmhToMs);
}
