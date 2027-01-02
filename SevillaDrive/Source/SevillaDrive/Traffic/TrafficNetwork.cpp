#include "Traffic/TrafficNetwork.h"
#include "Algo/BinarySearch.h"

void FTrafficPath::Measure()
{
	Distances.Reset(Points.Num());
	for (int32 Index = 0; Index < Points.Num(); ++Index)
	{
		Distances.Add(Index == 0 ? 0.0f : Distances.Last() + static_cast<float>(FVector::Dist(Points[Index - 1], Points[Index])));
	}
}

FVector FTrafficPath::At(float Distance) const
{
	if (Points.Num() < 2)
	{
		return Points.IsEmpty() ? FVector::ZeroVector : Points[0];
	}
	const int32 After = FMath::Clamp(static_cast<int32>(Algo::UpperBound(Distances, Distance)), 1, Points.Num() - 1);
	const float Step = FMath::Max(Distances[After] - Distances[After - 1], UE_KINDA_SMALL_NUMBER);
	return FMath::Lerp(Points[After - 1], Points[After], FMath::Clamp((Distance - Distances[After - 1]) / Step, 0.0f, 1.0f));
}

FVector FTrafficPath::Direction(float Distance) const
{
	constexpr float Reach = 100.0f;
	return (At(FMath::Min(Distance + Reach, Length())) - At(FMath::Max(Distance - Reach, 0.0f))).GetSafeNormal2D();
}
