#include "Traffic/PedestrianSimulation.h"
#include "Traffic/TrafficMath.h"

namespace
{
	constexpr float CrossingPace = 160.0f;
	constexpr float RunSpeed = 480.0f;
	constexpr float CatchUpSpeed = 190.0f;
	constexpr float LostDistance = 90.0f;
	constexpr float CrossChance = 0.45f;
	constexpr float AlertSeconds = 1.8f;
	constexpr float AlertSpeed = 120.0f;
	constexpr float PersonRadius = 38.0f;
	constexpr float DodgeMargin = 75.0f;
	constexpr float DodgeSeconds = 0.55f;
	constexpr float DodgeProbe = 170.0f;
	constexpr float SafeSeconds = 2.0f;
	constexpr float SightAlong = 5000.0f;
	constexpr int32 PlacementTries = 12;
	constexpr float TurnSpeed = 7.0f;

	FVector RightOf(const FVector& Forward)
	{
		return FVector(-Forward.Y, Forward.X, 0.0);
	}
}

void FPedestrianSimulation::Start(const FTrafficNetwork& InNetwork, int32 Count, int32 Seed)
{
	Network = &InNetwork;
	Random.Initialize(Seed);
	People.Reset();
	People.SetNum(Network->Walks.IsEmpty() ? 0 : Count);
	Clearance.Reset();
	Holds.Reset();
	Pushes = Dodges = Crossed = 0;
}

void FPedestrianSimulation::SetClearance(TArray<TArray<FWalkClearance>>&& InClearance)
{
	Clearance = MoveTemp(InClearance);
}

const FWalkClearance& FPedestrianSimulation::ClearanceAt(int32 Walk, float Distance) const
{
	static const FWalkClearance Free;
	if (!Clearance.IsValidIndex(Walk) || Clearance[Walk].IsEmpty())
	{
		return Free;
	}
	const float Length = FMath::Max(Network->Walks[Walk].Path.Length(), 1.0f);
	return Clearance[Walk][FMath::Clamp(FMath::RoundToInt32(Distance / Length * (Clearance[Walk].Num() - 1)), 0, Clearance[Walk].Num() - 1)];
}

FVector FPedestrianSimulation::Target(const FPedestrian& Person) const
{
	if (Person.State == EWalkState::Crossing)
	{
		const FTrafficPath& Path = Network->Crossings[Person.Crossing].Path;
		return Path.At(Person.CrossDistance) + RightOf(Path.Direction(Person.CrossDistance)) * Person.Side;
	}
	const FTrafficPath& Path = Network->Walks[Person.Walk].Path;
	return Path.At(Person.Distance) + RightOf(Path.Direction(Person.Distance)) * (Person.Side + ClearanceAt(Person.Walk, Person.Distance).Offset);
}

bool FPedestrianSimulation::TryPlace(FPedestrian& Person, const FVector& Center, float Near, float Far, FSightTest IsSeen)
{
	for (int32 Try = 0; Try < PlacementTries; ++Try)
	{
		const int32 Walk = Random.RandHelper(Network->Walks.Num());
		const float Length = Network->Walks[Walk].Path.Length();
		const float Distance = Random.FRandRange(0.0f, Length);
		const FVector Spot = Network->Walks[Walk].Path.At(Distance);
		const double Away = FVector::Dist2D(Spot, Center);
		// Los recorridos largos reciben más gente.
		if (Random.FRandRange(0.0f, 20000.0f) > Length || Away < Near || Away > Far || ClearanceAt(Walk, Distance).bBlocked || IsSeen(Spot))
		{
			continue;
		}
		const int32 Serial = Person.Serial + 1;
		Person = FPedestrian();
		Person.Serial = Serial;
		Person.Walk = Walk;
		Person.Distance = Distance;
		Person.Heading = Random.FRand() < 0.5f ? 1.0f : -1.0f;
		Person.Side = Random.FRandRange(-35.0f, 35.0f);
		Person.Pace = Random.FRandRange(105.0f, 155.0f);
		Person.Location = Target(Person);
		Person.Forward = Network->Walks[Walk].Path.Direction(Distance) * Person.Heading;
		return true;
	}
	return false;
}

void FPedestrianSimulation::Scatter(const FVector& Center, float Radius)
{
	for (FPedestrian& Person : People)
	{
		for (int32 Round = 0; Round < 12 && !TryPlace(Person, Center, 300.0f, Radius, [](const FVector&) { return false; }); ++Round)
		{
		}
	}
}

void FPedestrianSimulation::Recycle(const FVector& Center, float Near, float Far, FSightTest IsSeen)
{
	for (FPedestrian& Person : People)
	{
		const bool bKeep = Person.IsActive() && (FVector::Dist2D(Person.Location, Center) < Far * 1.2f || IsSeen(Person.Location));
		if (!bKeep && TryPlace(Person, Center, Near, Far, IsSeen))
		{
			return;
		}
	}
}

void FPedestrianSimulation::Move(FPedestrian& Person, const FVector& Goal, float MaxSpeed, float DeltaTime)
{
	const FVector Delta = Goal - Person.Location;
	const FVector Flat(Delta.X, Delta.Y, 0.0);
	const float Step = FMath::Min(static_cast<float>(Flat.Size()), MaxSpeed * DeltaTime);
	const FVector Way = Flat.GetSafeNormal();
	Person.Location += Way * Step;
	Person.Location.Z = FMath::FInterpTo(Person.Location.Z, Goal.Z, DeltaTime, 8.0f);
	Person.Speed = FMath::FInterpTo(Person.Speed, DeltaTime > 0.0f ? Step / DeltaTime : 0.0f, DeltaTime, 8.0f);
	if (Step > 0.2f * DeltaTime * 100.0f)
	{
		Person.Forward = FMath::VInterpNormalRotationTo(Person.Forward, Way, DeltaTime, FMath::RadiansToDegrees(TurnSpeed));
	}
}

void FPedestrianSimulation::Stroll(FPedestrian& Person, float DeltaTime)
{
	const FFootpath& Walk = Network->Walks[Person.Walk];
	const float Length = Walk.Path.Length();
	const bool bLost = FVector::Dist2D(Person.Location, Target(Person)) > LostDistance;
	const float From = Person.Distance;
	if (!bLost)
	{
		Person.Distance += Person.Heading * Person.Pace * DeltaTime;
	}
	if (Walk.bLoop)
	{
		Person.Distance = FMath::Fmod(Person.Distance + Length, Length);
	}
	const bool bEnd = !Walk.bLoop && (Person.Distance <= 0.0f || Person.Distance >= Length);
	if (bEnd || ClearanceAt(Person.Walk, Person.Distance + Person.Heading * 100.0f).bBlocked)
	{
		Person.Heading *= -1.0f;
		Person.Distance = FMath::Clamp(From, 0.0f, Length);
	}
	Move(Person, Target(Person), bLost ? CatchUpSpeed : Person.Pace * 1.3f, DeltaTime);

	for (int32 Index = 0; Index < Network->Crossings.Num(); ++Index)
	{
		const FFootCrossing& Crossing = Network->Crossings[Index];
		for (int32 End = 0; End < 2; ++End)
		{
			const FLanePoint& Spot = Crossing.Ends[End];
			const bool bReached = Spot.Lane == Person.Walk && (From - Spot.Distance) * (Person.Distance - Spot.Distance) <= 0.0f && From != Person.Distance && FMath::Abs(From - Person.Distance) < 100.0f;
			if (bReached && Index != Person.LastCrossing && Random.FRand() < CrossChance)
			{
				Person.State = EWalkState::Waiting;
				Person.Crossing = Index;
				Person.End = End;
				Person.Waited = 0.0f;
				return;
			}
		}
	}
}

bool FPedestrianSimulation::MayCross(const FPedestrian& Person, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles) const
{
	const FFootCrossing& Crossing = Network->Crossings[Person.Crossing];
	const float Seconds = Crossing.Path.Length() / CrossingPace;
	for (const FTrafficStop& Signal : Crossing.Signals)
	{
		if (TrafficMath::RedLeft(Signal.Controller, Network->Controllers[Signal.Controller], Signal.Phase, Traffic.GetTime()) < FMath::Min(Seconds, TrafficMath::WalkSeconds - 2.0f))
		{
			return false;
		}
	}
	for (const FLanePoint& Lane : Crossing.Lanes)
	{
		float Gap = 0.0f;
		float Speed = 0.0f;
		if (Traffic.FindApproaching(Lane, SightAlong, Gap, Speed) && (Gap < 120.0f || Gap < Speed * (SafeSeconds + (Crossing.Signals.IsEmpty() ? Seconds * 0.5f : 0.0f))))
		{
			return false;
		}
	}
	const FVector Middle = Crossing.Path.At(Crossing.Path.Length() * 0.5f);
	for (const FRoadObstacle& Obstacle : Obstacles)
	{
		const FVector Delta = Middle - Obstacle.Location;
		const double Closing = Obstacle.Velocity | Delta.GetSafeNormal2D();
		if (Closing > AlertSpeed && Delta.Size2D() < Closing * (SafeSeconds + Seconds * 0.5) + Crossing.Path.Length() * 0.5)
		{
			return false;
		}
	}
	return true;
}

void FPedestrianSimulation::Wait(FPedestrian& Person, float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles)
{
	const FFootCrossing& Crossing = Network->Crossings[Person.Crossing];
	const float Length = Crossing.Path.Length();
	const FVector Kerb = Crossing.Path.At(Person.End == 0 ? 0.0f : Length);
	const FVector Facing = Crossing.Path.Direction(Length * 0.5f) * (Person.End == 0 ? 1.0 : -1.0);
	Person.Waited += DeltaTime;
	Move(Person, Kerb + RightOf(Facing) * Person.Side - Facing * 20.0, Person.Pace, DeltaTime);
	Person.Forward = FMath::VInterpNormalRotationTo(Person.Forward, Facing, DeltaTime, 240.0f);
	if (Person.Waited > 0.8f && MayCross(Person, Traffic, Obstacles))
	{
		Person.State = EWalkState::Crossing;
		Person.CrossDistance = Person.End == 0 ? 0.0f : Length;
		Person.Side *= Person.End == 0 ? 1.0f : -1.0f;
	}
}

void FPedestrianSimulation::Cross(FPedestrian& Person, float DeltaTime)
{
	const FFootCrossing& Crossing = Network->Crossings[Person.Crossing];
	const float Way = Person.End == 0 ? 1.0f : -1.0f;
	if (FVector::Dist2D(Person.Location, Target(Person)) < LostDistance)
	{
		Person.CrossDistance += Way * CrossingPace * DeltaTime;
	}
	Move(Person, Target(Person), CrossingPace * 1.3f, DeltaTime);
	if (Person.CrossDistance < 0.0f || Person.CrossDistance > Crossing.Path.Length())
	{
		const FLanePoint& Exit = Crossing.Ends[1 - Person.End];
		Person.State = EWalkState::Walking;
		Person.LastCrossing = Person.Crossing;
		Person.Walk = Exit.Lane;
		Person.Distance = Exit.Distance;
		Person.Heading = Random.FRand() < 0.5f ? 1.0f : -1.0f;
		++Crossed;
	}
}

void FPedestrianSimulation::Watch(FPedestrian& Person, const FRoadObstacle& Obstacle, FClearTest IsClear)
{
	const double Speed = Obstacle.Velocity.Size2D();
	const FVector Delta = Person.Location - Obstacle.Location;
	if (Speed < AlertSpeed || FMath::Abs(Delta.Z) > 300.0)
	{
		return;
	}
	const FVector Way = Obstacle.Velocity.GetSafeNormal2D();
	const FVector Side = RightOf(Way);
	const double Ahead = Delta | Way;
	const double Away = Delta | Side;
	const double Danger = Obstacle.HalfWidth + PersonRadius + DodgeMargin;
	if (Ahead < -Obstacle.HalfLength || Ahead > Speed * AlertSeconds + Obstacle.HalfLength || FMath::Abs(Away) > Danger)
	{
		return;
	}
	FVector Escape = Side * (Away >= 0.0 ? 1.0 : -1.0);
	if (!IsClear(Person.Location, Person.Location + Escape * DodgeProbe) && IsClear(Person.Location, Person.Location - Escape * DodgeProbe * 1.8))
	{
		Escape *= -1.0;
	}
	Dodges += Person.DodgeLeft > 0.0f ? 0 : 1;
	// Mientras sigue en peligro no cambia de lado.
	Person.DodgeDirection = Person.DodgeLeft > 0.0f ? Person.DodgeDirection : Escape;
	Person.DodgeLeft = DodgeSeconds;
}

void FPedestrianSimulation::PushOut(FPedestrian& Person, const FRoadObstacle& Obstacle)
{
	const FVector Delta = Person.Location - Obstacle.Location;
	const FVector Side = RightOf(Obstacle.Forward);
	const double Along = Delta | Obstacle.Forward;
	const double Away = Delta | Side;
	const double Inside = Obstacle.HalfWidth + PersonRadius - FMath::Abs(Away);
	if (Inside > 0.0 && FMath::Abs(Along) < Obstacle.HalfLength + PersonRadius && FMath::Abs(Delta.Z) < 250.0)
	{
		Person.Location += Side * (Away >= 0.0 ? Inside : -Inside);
		Pushes += Obstacle.Velocity.Size2D() > AlertSpeed ? 1 : 0;
	}
}

void FPedestrianSimulation::Step(float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles, FClearTest IsClear)
{
	for (FPedestrian& Person : People)
	{
		if (!Person.IsActive())
		{
			continue;
		}
		for (const FRoadObstacle& Obstacle : Obstacles)
		{
			Watch(Person, Obstacle, IsClear);
		}
		if (Person.DodgeLeft > 0.0f)
		{
			Person.DodgeLeft -= DeltaTime;
			const FVector Goal = Person.Location + Person.DodgeDirection * 100.0;
			Move(Person, IsClear(Person.Location, Goal) ? Goal : Person.Location, RunSpeed, DeltaTime);
		}
		else if (Person.State == EWalkState::Waiting)
		{
			Wait(Person, DeltaTime, Traffic, Obstacles);
		}
		else if (Person.State == EWalkState::Crossing)
		{
			Cross(Person, DeltaTime);
		}
		else
		{
			Stroll(Person, DeltaTime);
		}
		for (const FRoadObstacle& Obstacle : Obstacles)
		{
			PushOut(Person, Obstacle);
		}
	}
	CollectHolds();
}

void FPedestrianSimulation::CollectHolds()
{
	constexpr float Before = 480.0f;
	constexpr float After = 210.0f;
	constexpr float RequestSeconds = 1.0f;
	Holds.Reset();
	for (const FPedestrian& Person : People)
	{
		const bool bAsking = Person.State == EWalkState::Waiting && Person.Waited > RequestSeconds && Network->Crossings[Person.Crossing].Signals.IsEmpty();
		if (!Person.IsActive() || (Person.State != EWalkState::Crossing && !bAsking))
		{
			continue;
		}
		const FFootCrossing& Crossing = Network->Crossings[Person.Crossing];
		for (const FLanePoint& Lane : Crossing.Lanes)
		{
			if (bAsking)
			{
				Holds.Add({ Lane, false });
				continue;
			}
			const FVector Spot = Network->Lanes[Lane.Lane].Path.At(Lane.Distance);
			const FVector Way = Crossing.Path.Direction(0.0f) * (Person.End == 0 ? 1.0 : -1.0);
			const double Left = (Spot - Person.Location) | Way;
			if (Left > -After)
			{
				Holds.Add({ Lane, Left < Before });
			}
		}
	}
}
