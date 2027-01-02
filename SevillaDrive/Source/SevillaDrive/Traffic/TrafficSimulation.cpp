#include "Traffic/TrafficSimulation.h"
#include "Traffic/TrafficMath.h"

namespace
{
	constexpr float NoLimit = TNumericLimits<float>::Max();
	constexpr float RestGap = 220.0f;
	constexpr float StopLineGap = 60.0f;
	constexpr float SightAhead = 9000.0f;
	constexpr float StoppedSpeed = 25.0f;
	/** A esta distancia del cruce se pide paso. */
	constexpr float RequestDistance = 2600.0f;
	constexpr float YieldSeconds = 3.2f;
	/** Tras esperar esto, se entra en el primer hueco aunque otro tenga preferencia. */
	constexpr float PatienceSeconds = 9.0f;
	constexpr float StarvingSeconds = 18.0f;
	constexpr float SafeBraking = 330.0f;
	constexpr float SideClearance = 130.0f;
	constexpr float ObstacleStep = 200.0f;
	constexpr float StraightDegrees = 25.0f;
	constexpr int32 PlacementTries = 24;
	constexpr float PlacementMargin = 900.0f;

	float DegreesTurned(const FTrafficLane& Lane)
	{
		const FVector In = Lane.Path.Direction(0.0f);
		const FVector Out = Lane.Path.Direction(Lane.Path.Length());
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(static_cast<float>(In | Out), -1.0f, 1.0f)));
	}
}

void FTrafficSimulation::Start(const FTrafficNetwork& InNetwork, TConstArrayView<FTrafficCarType> InTypes, int32 Count, int32 Seed)
{
	Network = &InNetwork;
	Types = TArray<FTrafficCarType>(InTypes);
	Random.Initialize(Seed);
	Cars.Reset();
	Cars.SetNum(Types.IsEmpty() ? 0 : Count);
	float Total = 0.0f;
	for (const FTrafficCarType& Type : Types)
	{
		Total += Type.Weight;
	}
	for (FTrafficCar& Car : Cars)
	{
		float Pick = Random.FRandRange(0.0f, Total);
		while (Car.Type < Types.Num() - 1 && Pick > Types[Car.Type].Weight)
		{
			Pick -= Types[Car.Type++].Weight;
		}
	}
	Origins.Reset();
	Origins.SetNum(Network->Lanes.Num());
	for (int32 Lane = 0; Lane < Network->Lanes.Num(); ++Lane)
	{
		for (const int32 Next : Network->Lanes[Lane].Next)
		{
			Origins[Next].Add(Lane);
		}
	}
	Time = 0.0;
	LongestWait = 0.0f;
	RedLightsRun = Finished = Overlaps = 0;
	Index();
}

void FTrafficSimulation::Index()
{
	const int32 Count = Network->Lanes.Num();
	for (TArray<TArray<int32>>* Lists : { &Occupants, &Tails, &Holders })
	{
		Lists->SetNum(Count);
		for (TArray<int32>& List : *Lists)
		{
			List.Reset();
		}
	}
	for (int32 CarIndex = 0; CarIndex < Cars.Num(); ++CarIndex)
	{
		const FTrafficCar& Car = Cars[CarIndex];
		if (!Car.IsActive())
		{
			continue;
		}
		Occupants[Car.Lane].Add(CarIndex);
		if (Car.Previous != INDEX_NONE && Car.Distance < Types[Car.Type].Length)
		{
			Tails[Car.Previous].Add(CarIndex);
		}
		if (Car.Reserved != INDEX_NONE)
		{
			Holders[Car.Reserved].Add(CarIndex);
		}
	}
	for (TArray<int32>& List : Occupants)
	{
		List.Sort([this](int32 A, int32 B) { return Cars[A].Distance > Cars[B].Distance; });
	}
}

int32 FTrafficSimulation::ChooseNext(const FTrafficCar& Car, int32 Lane)
{
	TArray<int32, TInlineAllocator<8>> Options;
	for (const int32 Next : Network->Lanes[Lane].Next)
	{
		const TArray<int32>& Beyond = Network->Lanes[Next].Next;
		const bool bNarrow = !Beyond.IsEmpty() && Network->Lanes[Beyond[0]].Rank < 2;
		if (!Types[Car.Type].bLarge || !bNarrow)
		{
			Options.Add(Next);
		}
	}
	const TArrayView<const int32> Pool = Options.IsEmpty() ? TArrayView<const int32>(Network->Lanes[Lane].Next) : TArrayView<const int32>(Options);
	return Pool.IsEmpty() ? INDEX_NONE : Pool[Random.RandHelper(Pool.Num())];
}

void FTrafficSimulation::Enter(FTrafficCar& Car, int32 Lane, float Distance)
{
	const bool bFresh = Car.Lane == INDEX_NONE;
	Car.BeforePrevious = bFresh ? INDEX_NONE : Car.Previous;
	Car.Previous = Car.Lane;
	Car.Lane = Lane;
	Car.Distance = Distance;
	Car.Next = ChooseNext(Car, Lane);
	Car.bStarving = false;
	if (!Network->Lanes[Lane].bTurn)
	{
		Car.Reserved = INDEX_NONE;
	}
}

bool FTrafficSimulation::HasRoom(int32 Lane, float Distance, float Length) const
{
	for (const int32 Other : Occupants[Lane])
	{
		const float Front = Cars[Other].Distance;
		if (Front > Distance - Length - PlacementMargin && Front - Types[Cars[Other].Type].Length < Distance + PlacementMargin)
		{
			return false;
		}
	}
	return Tails[Lane].IsEmpty();
}

bool FTrafficSimulation::TryPlace(FTrafficCar& Car, const FVector& Center, float Near, float Far, FSightTest IsSeen)
{
	const float Length = Types[Car.Type].Length;
	for (int32 Try = 0; Try < PlacementTries; ++Try)
	{
		const int32 Lane = Random.RandHelper(Network->Lanes.Num());
		const FTrafficLane& Data = Network->Lanes[Lane];
		// Lejos del principio, por si alguien está entrando desde el cruce.
		const float First = Length + (Origins[Lane].IsEmpty() ? 0.0f : PlacementMargin * 1.7f);
		const float Room = Data.Path.Length() - First - 200.0f;
		if (Data.bTurn || Room <= 0.0f || (Types[Car.Type].bLarge && Data.Rank < 2) || Random.FRandRange(0.0f, 16000.0f) > Room)
		{
			continue;
		}
		const float Distance = First + Random.FRandRange(0.0f, Room);
		const FVector Spot = Data.Path.At(Distance);
		const double Away = FVector::Dist2D(Spot, Center);
		const bool bAtSignal = Data.Stops.ContainsByPredicate([&](const FTrafficStop& Stop) { return Stop.Distance > Distance && Stop.Distance < Distance + PlacementMargin * 2.0f; });
		if (Away < Near || Away > Far || bAtSignal || !HasRoom(Lane, Distance, Length) || IsSeen(Spot))
		{
			continue;
		}
		const int32 Type = Car.Type;
		const int32 Serial = Car.Serial + 1;
		Car = FTrafficCar();
		Car.Type = Type;
		Car.Serial = Serial;
		Enter(Car, Lane, Distance);
		Car.Speed = Data.Speed * 0.6f;
		Index();
		return true;
	}
	return false;
}

void FTrafficSimulation::Scatter(const FVector& Center, float Radius)
{
	for (FTrafficCar& Car : Cars)
	{
		for (int32 Round = 0; Round < 8 && !TryPlace(Car, Center, 2500.0f, Radius, [](const FVector&) { return false; }); ++Round)
		{
		}
	}
}

void FTrafficSimulation::Remove(int32 CarIndex)
{
	FTrafficCar& Car = Cars[CarIndex];
	const int32 Type = Car.Type;
	const int32 Serial = Car.Serial;
	Car = FTrafficCar();
	Car.Type = Type;
	Car.Serial = Serial;
	Index();
}

void FTrafficSimulation::Recycle(const FVector& Center, float Near, float Far, FSightTest IsSeen)
{
	for (int32 CarIndex = 0; CarIndex < Cars.Num(); ++CarIndex)
	{
		FTrafficCar& Car = Cars[CarIndex];
		if (Car.IsActive())
		{
			const FVector Spot = PointBehind(Car, 0.0f);
			if (FVector::Dist2D(Spot, Center) < Far * 1.2f || IsSeen(Spot))
			{
				continue;
			}
			Remove(CarIndex);
		}
		// Uno por llamada: colocar cuesta trazados.
		if (TryPlace(Car, Center, Near, Far, IsSeen))
		{
			return;
		}
	}
}

FVector FTrafficSimulation::PointBehind(const FTrafficCar& Car, float Back) const
{
	float Distance = Car.Distance - Back;
	if (Distance >= 0.0f || Car.Previous == INDEX_NONE)
	{
		return Network->Lanes[Car.Lane].Path.At(Distance);
	}
	Distance += Network->Lanes[Car.Previous].Path.Length();
	if (Distance >= 0.0f || Car.BeforePrevious == INDEX_NONE)
	{
		return Network->Lanes[Car.Previous].Path.At(Distance);
	}
	return Network->Lanes[Car.BeforePrevious].Path.At(Distance + Network->Lanes[Car.BeforePrevious].Path.Length());
}

bool FTrafficSimulation::FindApproaching(const FLanePoint& Point, float Reach, float& OutGap, float& OutSpeed) const
{
	OutGap = Reach;
	const auto Consider = [&](int32 Lane, float Limit, float Extra)
	{
		for (const int32 CarIndex : Occupants[Lane])
		{
			const FTrafficCar& Car = Cars[CarIndex];
			const float Gap = Limit - Car.Distance + Extra;
			if (Gap > -Types[Car.Type].Length && Gap < OutGap)
			{
				OutGap = Gap;
				OutSpeed = Car.Speed;
			}
		}
	};
	Consider(Point.Lane, Point.Distance, 0.0f);
	for (const int32 Origin : Origins[Point.Lane])
	{
		Consider(Origin, Network->Lanes[Origin].Path.Length(), Point.Distance);
	}
	return OutGap < Reach;
}

void FTrafficSimulation::LookAhead(int32 CarIndex, FAhead& Out) const
{
	const FTrafficCar& Car = Cars[CarIndex];
	const auto Consider = [&](int32 Other, float Gap)
	{
		if (Other != CarIndex && Gap < Out.Gap)
		{
			Out.Gap = Gap;
			Out.Speed = Cars[Other].Speed;
		}
	};
	float Travelled = -Car.Distance;
	int32 Lane = Car.Lane;
	int32 Next = Car.Next;
	for (int32 Hop = 0; Hop < 3 && Lane != INDEX_NONE && Travelled < SightAhead; ++Hop)
	{
		for (const int32 Other : Occupants[Lane])
		{
			if (Hop > 0 || Cars[Other].Distance > Car.Distance || (Cars[Other].Distance == Car.Distance && Other < CarIndex))
			{
				Consider(Other, Travelled + Cars[Other].Distance - Types[Cars[Other].Type].Length);
			}
		}
		Travelled += Network->Lanes[Lane].Path.Length();
		for (const int32 Other : Tails[Lane])
		{
			Consider(Other, Travelled + Cars[Other].Distance - Types[Cars[Other].Type].Length);
		}
		Lane = Next;
		Next = Lane != INDEX_NONE && Network->Lanes[Lane].bTurn && !Network->Lanes[Lane].Next.IsEmpty() ? Network->Lanes[Lane].Next[0] : INDEX_NONE;
	}
}

float FTrafficSimulation::ObstacleGap(const FTrafficCar& Car, const FRoadObstacle& Obstacle) const
{
	const FVector Nose = PointBehind(Car, 0.0f);
	const float Reach = FMath::Max(1200.0f, Car.Speed * Car.Speed / 500.0f + 1000.0f);
	if (FVector::Dist2D(Nose, Obstacle.Location) > Reach + Obstacle.HalfLength || FMath::Abs(Nose.Z - Obstacle.Location.Z) > 400.0)
	{
		return NoLimit;
	}
	const FVector Side(-Obstacle.Forward.Y, Obstacle.Forward.X, 0.0);
	int32 Lane = Car.Lane;
	float Offset = 0.0f;
	for (float Ahead = 0.0f; Ahead < Reach; Ahead += ObstacleStep)
	{
		float Along = Car.Distance + Ahead - Offset;
		if (Along > Network->Lanes[Lane].Path.Length())
		{
			const int32 Next = Lane == Car.Lane ? Car.Next : Network->Lanes[Lane].bTurn && !Network->Lanes[Lane].Next.IsEmpty() ? Network->Lanes[Lane].Next[0] : INDEX_NONE;
			if (Next == INDEX_NONE)
			{
				return NoLimit;
			}
			Offset += Network->Lanes[Lane].Path.Length();
			Along -= Network->Lanes[Lane].Path.Length();
			Lane = Next;
		}
		const FVector Delta = Network->Lanes[Lane].Path.At(Along) - Obstacle.Location;
		if (FMath::Abs(Delta | Obstacle.Forward) < Obstacle.HalfLength + 40.0f && FMath::Abs(Delta | Side) < Obstacle.HalfWidth + SideClearance)
		{
			return FMath::Max(Ahead - ObstacleStep * 0.5f, 0.0f);
		}
	}
	return NoLimit;
}

float FTrafficSimulation::StopGap(const FTrafficCar& Car, TConstArrayView<FLaneHold> Holds) const
{
	float Closest = NoLimit;
	const auto Consider = [&](int32 Lane, float Offset)
	{
		for (const FTrafficStop& Stop : Network->Lanes[Lane].Stops)
		{
			const float Gap = Offset + Stop.Distance - Car.Distance;
			const ESignal Light = TrafficMath::Signal(Stop.Controller, Network->Controllers[Stop.Controller], Stop.Phase, Time);
			const float Left = TrafficMath::PassLeft(Stop.Controller, Network->Controllers[Stop.Controller], Stop.Phase, Time);
			const bool bPasses = Light == ESignal::Amber && (Gap < Car.Speed * Left * 0.85f || TrafficMath::BrakingToStop(Car.Speed, Gap) > TrafficMath::MaxBraking);
			if (Gap > 0.0f && Light != ESignal::Green && !bPasses)
			{
				Closest = FMath::Min(Closest, Gap);
			}
		}
		for (const FLaneHold& Hold : Holds)
		{
			const float Gap = Offset + Hold.Point.Distance - Car.Distance - 260.0f;
			if (Hold.Point.Lane == Lane && Gap > (Hold.bOccupied ? -200.0f : 0.0f) && (Hold.bOccupied || TrafficMath::BrakingToStop(Car.Speed, Gap) < SafeBraking))
			{
				Closest = FMath::Min(Closest, FMath::Max(Gap, 1.0f));
			}
		}
	};
	Consider(Car.Lane, 0.0f);
	if (Car.Next != INDEX_NONE)
	{
		const float Length = Network->Lanes[Car.Lane].Path.Length();
		Consider(Car.Next, Length);
		if (Network->Lanes[Car.Next].bTurn && !Network->Lanes[Car.Next].Next.IsEmpty())
		{
			Consider(Network->Lanes[Car.Next].Next[0], Length + Network->Lanes[Car.Next].Path.Length());
		}
	}
	return Closest;
}

bool FTrafficSimulation::IsRedAhead(const FTrafficCar& Car) const
{
	for (const FTrafficStop& Stop : Network->Lanes[Car.Lane].Stops)
	{
		if (Stop.Distance > Car.Distance && TrafficMath::Signal(Stop.Controller, Network->Controllers[Stop.Controller], Stop.Phase, Time) != ESignal::Green)
		{
			return true;
		}
	}
	return false;
}

bool FTrafficSimulation::MustYield(int32 CarIndex, int32 Conflict) const
{
	const FTrafficCar& Car = Cars[CarIndex];
	const FTrafficLane& Mine = Network->Lanes[Car.Lane];
	const bool bBend = DegreesTurned(Network->Lanes[Car.Next]) > StraightDegrees;
	for (const int32 Origin : Origins[Conflict])
	{
		const FTrafficLane& Theirs = Network->Lanes[Origin];
		const bool bPriority = Theirs.Rank > Mine.Rank || (Theirs.Rank == Mine.Rank && bBend && DegreesTurned(Network->Lanes[Conflict]) <= StraightDegrees);
		if (Origin == Car.Lane)
		{
			continue;
		}
		for (const int32 Other : Occupants[Origin])
		{
			const FTrafficCar& Rival = Cars[Other];
			const float Left = Theirs.Path.Length() - Rival.Distance;
			if (Rival.Next != Conflict)
			{
				continue;
			}
			if (Rival.bStarving && !(Car.bStarving && (Car.Waited > Rival.Waited || (Car.Waited == Rival.Waited && CarIndex < Other))))
			{
				return true;
			}
			if (bPriority && Car.Waited < PatienceSeconds && Left < FMath::Max(Rival.Speed, 300.0f) * YieldSeconds && !IsRedAhead(Rival))
			{
				return true;
			}
		}
	}
	return false;
}

bool FTrafficSimulation::MayTurn(int32 CarIndex) const
{
	const FTrafficCar& Car = Cars[CarIndex];
	const FTrafficLane& Turn = Network->Lanes[Car.Next];
	for (const int32 Conflict : Turn.Conflicts)
	{
		// Los que salen del mismo carril van en fila hasta que se separan.
		const auto IsRival = [&](int32 Holder)
		{
			const FTrafficCar& Other = Cars[Holder];
			return Holder != CarIndex && Other.Lane != Car.Lane && Other.Previous != Car.Lane && Other.BeforePrevious != Car.Lane;
		};
		if (Holders[Conflict].ContainsByPredicate(IsRival) || Tails[Conflict].ContainsByPredicate(IsRival))
		{
			return false;
		}
		if (MustYield(CarIndex, Conflict))
		{
			return false;
		}
	}
	return HasExit(CarIndex);
}

bool FTrafficSimulation::HasExit(int32 CarIndex) const
{
	const FTrafficCar& Car = Cars[CarIndex];
	const FTrafficLane& Turn = Network->Lanes[Car.Next];
	if (Turn.Next.IsEmpty())
	{
		return true;
	}
	float Room = Network->Lanes[Turn.Next[0]].Path.Length() + 2000.0f;
	for (const int32 Other : Occupants[Turn.Next[0]])
	{
		const FTrafficCar& Leader = Cars[Other];
		Room = FMath::Min(Room, Leader.Distance - Types[Leader.Type].Length + Leader.Speed * 1.5f);
	}
	for (const int32 Other : Holders[Car.Next])
	{
		Room -= Other == CarIndex ? 0.0f : Types[Cars[Other].Type].Length + RestGap;
	}
	return Room > Types[Car.Type].Length + RestGap;
}

float FTrafficSimulation::Plan(int32 CarIndex, TConstArrayView<FRoadObstacle> Obstacles, TConstArrayView<FLaneHold> Holds, float DeltaTime)
{
	FTrafficCar& Car = Cars[CarIndex];
	const FTrafficLane& Lane = Network->Lanes[Car.Lane];
	const float ToEnd = Lane.Path.Length() - Car.Distance;
	float Desired = Lane.Speed;
	if (Car.Next != INDEX_NONE)
	{
		Desired = FMath::Min(Desired, TrafficMath::SpeedBefore(Network->Lanes[Car.Next].Speed, ToEnd));
	}

	const float Stop = StopGap(Car, Holds);
	float Result = TrafficMath::Follow(Car.Speed, Desired, NoLimit, 0.0f, 0.0f);
	if (Stop < NoLimit)
	{
		Result = FMath::Min(Result, TrafficMath::Follow(Car.Speed, Desired, Stop, 0.0f, StopLineGap));
	}
	if (Car.Next != INDEX_NONE && Network->Lanes[Car.Next].bTurn && ToEnd < RequestDistance)
	{
		const bool bStopsBefore = Stop < ToEnd;
		Car.bStarving = !bStopsBefore && Car.Waited > StarvingSeconds && Occupants[Car.Lane][0] == CarIndex && HasExit(CarIndex);
		if (bStopsBefore || (Car.Reserved == Car.Next && Car.Speed < StoppedSpeed && !MayTurn(CarIndex)))
		{
			Holders[Car.Next].Remove(CarIndex);
			Car.Reserved = INDEX_NONE;
		}
		else if (Car.Reserved != Car.Next && MayTurn(CarIndex))
		{
			Car.Reserved = Car.Next;
			Holders[Car.Next].AddUnique(CarIndex);
		}
		if (Car.Reserved != Car.Next)
		{
			Result = FMath::Min(Result, TrafficMath::Follow(Car.Speed, Desired, ToEnd, 0.0f, StopLineGap));
		}
	}

	FAhead Ahead;
	LookAhead(CarIndex, Ahead);
	if (Ahead.Gap < NoLimit)
	{
		Result = FMath::Min(Result, TrafficMath::Follow(Car.Speed, Desired, Ahead.Gap, Ahead.Speed, RestGap));
	}
	bool bBlocked = false;
	for (const FRoadObstacle& Obstacle : Obstacles)
	{
		const float Gap = ObstacleGap(Car, Obstacle);
		if (Gap < NoLimit)
		{
			const float Along = FMath::Max(0.0f, static_cast<float>(Obstacle.Velocity | Lane.Path.Direction(Car.Distance)));
			Result = FMath::Min(Result, TrafficMath::Follow(Car.Speed, Desired, Gap, Along, RestGap));
			bBlocked |= Gap < 900.0f;
		}
	}
	Car.Blocked = bBlocked && Car.Speed < StoppedSpeed ? Car.Blocked + DeltaTime : 0.0f;
	return Result;
}

void FTrafficSimulation::CountRedLights(const FTrafficCar& Car, float From, float To)
{
	for (const FTrafficStop& Stop : Network->Lanes[Car.Lane].Stops)
	{
		if (From < Stop.Distance && To >= Stop.Distance && TrafficMath::Signal(Stop.Controller, Network->Controllers[Stop.Controller], Stop.Phase, Time) == ESignal::Red)
		{
			++RedLightsRun;
		}
	}
}

void FTrafficSimulation::Advance(FTrafficCar& Car, float DeltaTime)
{
	Car.Speed = FMath::Max(0.0f, Car.Speed + Car.Acceleration * DeltaTime);
	Car.Waited = Car.Speed < StoppedSpeed ? Car.Waited + DeltaTime : 0.0f;
	const float From = Car.Distance;
	Car.Distance += Car.Speed * DeltaTime;
	CountRedLights(Car, From, Car.Distance);
	const float Length = Network->Lanes[Car.Lane].Path.Length();
	if (Car.Distance < Length)
	{
		return;
	}
	if (Car.Next == INDEX_NONE)
	{
		Car.Lane = INDEX_NONE;
		Car.Reserved = INDEX_NONE;
		++Finished;
		return;
	}
	Enter(Car, Car.Next, Car.Distance - Length);
}

void FTrafficSimulation::Step(float DeltaTime, TConstArrayView<FRoadObstacle> Obstacles, TConstArrayView<FLaneHold> Holds)
{
	Time += DeltaTime;
	bool bAnyBlocked = false;
	for (int32 CarIndex = 0; CarIndex < Cars.Num(); ++CarIndex)
	{
		if (Cars[CarIndex].IsActive())
		{
			Cars[CarIndex].Acceleration = Plan(CarIndex, Obstacles, Holds, DeltaTime);
			bAnyBlocked |= Cars[CarIndex].Blocked > 0.0f;
		}
	}
	for (FTrafficCar& Car : Cars)
	{
		if (Car.IsActive())
		{
			Advance(Car, DeltaTime);
			// Las colas que forma un obstáculo no cuentan como atasco propio.
			LongestWait = bAnyBlocked ? LongestWait : FMath::Max(LongestWait, Car.Waited);
		}
	}
	Index();
	for (const TArray<int32>& List : Occupants)
	{
		for (int32 Rank = 1; Rank < List.Num(); ++Rank)
		{
			const FTrafficCar& Leader = Cars[List[Rank - 1]];
			Overlaps += Leader.Distance - Types[Leader.Type].Length < Cars[List[Rank]].Distance ? 1 : 0;
		}
	}
}
