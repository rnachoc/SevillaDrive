#include "TrafficFile.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Traffic/PedestrianSimulation.h"
#include "Traffic/TrafficMath.h"
#include "Traffic/TrafficSimulation.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr float StepSeconds = 1.0f / 30.0f;
	constexpr int32 CarCount = 60;
	constexpr int32 PeopleCount = 60;
	const FVector River(0.0, 0.0, 0.0);

	bool Load(FAutomationTestBase& Test, FTrafficNetwork& OutNetwork)
	{
		const FString Path = FPaths::ProjectDir() / TEXT("../Tools/geo/data/out/traffic.json");
		FString Json;
		if (!FFileHelper::LoadFileToString(Json, *Path))
		{
			Test.AddWarning(TEXT("Falta traffic.json: se genera con python -m sevilla_geo.build."));
			return false;
		}
		FString Error;
		return Test.TestTrue(TEXT("Lee la red"), ReadTrafficNetwork(Json, OutNetwork, Error)) || !Error.IsEmpty();
	}

	TArray<FTrafficCarType> MakeTypes()
	{
		FTrafficCarType Bus;
		Bus.Length = 1200.0f;
		Bus.FrontOverhang = 270.0f;
		Bus.WheelBase = 590.0f;
		Bus.Weight = 0.08f;
		Bus.bLarge = true;
		return { FTrafficCarType(), Bus };
	}

	const auto Unseen = [](const FVector&) { return false; };
	const auto Open = [](const FVector&, const FVector&) { return true; };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrafficMathTest, "SevillaDrive.Traffic.Math", TestFlags)
bool FTrafficMathTest::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("Acelera con la calle libre"), TrafficMath::Follow(500.0f, 1300.0f, 1e6f, 0.0f, 200.0f) > 100.0f);
	TestTrue(TEXT("Frena al acercarse a uno parado"), TrafficMath::Follow(1300.0f, 1300.0f, 2500.0f, 0.0f, 200.0f) < -200.0f);
	TestTrue(TEXT("No frena más de lo posible"), TrafficMath::Follow(3000.0f, 1300.0f, 1.0f, 0.0f, 200.0f) >= -TrafficMath::MaxBraking);
	const TrafficMath::FFlatBox Car{FVector2D::ZeroVector, FVector2D(1.0, 0.0), FVector2D(200.0, 90.0)};
	TrafficMath::FFlatBox Other = Car;
	Other.Center = FVector2D(0.0, 200.0);
	TestFalse(TEXT("Dos coches en carriles contiguos no se tocan"), TrafficMath::Overlap(Car, Other));
	Other.Forward = FVector2D(0.0, 1.0);
	TestTrue(TEXT("Atravesado sí llega"), TrafficMath::Overlap(Car, Other));
	Other.Center = FVector2D(320.0, 320.0);
	Other.Forward = FVector2D(1.0, 1.0).GetSafeNormal();
	TestFalse(TEXT("En diagonal junto a la esquina no"), TrafficMath::Overlap(Car, Other));
	for (int32 Phases = 1; Phases < 3; ++Phases)
	{
		int32 BothOpen = 0;
		float Red = 0.0f;
		for (float Time = 0.0f; Time < TrafficMath::CycleSeconds(Phases); Time += 0.1f)
		{
			int32 Passing = 0;
			for (int32 Phase = 0; Phase < Phases; ++Phase)
			{
				Passing += TrafficMath::Signal(3, Phases, Phase, Time) != ESignal::Red ? 1 : 0;
			}
			BothOpen += Passing > 1 ? 1 : 0;
			Red = FMath::Max(Red, TrafficMath::RedLeft(3, Phases, 0, Time));
		}
		TestEqual(TEXT("Nunca pasan dos fases a la vez"), BothOpen, 0);
		TestTrue(TEXT("El rojo da tiempo a cruzar"), Red > 20.0f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrafficHalfHourTest, "SevillaDrive.Traffic.HalfHour", TestFlags)
bool FTrafficHalfHourTest::RunTest(const FString& Parameters)
{
	FTrafficNetwork Network;
	if (!Load(*this, Network))
	{
		return true;
	}
	for (const int32 Seed : { 1, 2, 3 })
	{
		FTrafficSimulation Traffic;
		FPedestrianSimulation People;
		Traffic.Start(Network, MakeTypes(), CarCount, Seed);
		People.Start(Network, PeopleCount, Seed);
		Traffic.Scatter(River, 60000.0f);
		People.Scatter(River, 60000.0f);
		float Worst = 0.0f;
		for (int32 Step = 0; Step < 30 * 60 * 30; ++Step)
		{
			Traffic.Step(StepSeconds, {}, People.GetHolds());
			People.Step(StepSeconds, Traffic, {}, Open);
			if (Step % 30 == 0)
			{
				Traffic.Recycle(River, 0.0f, 90000.0f, Unseen);
			}
			for (const FTrafficCar& Car : Traffic.GetCars())
			{
				if (Car.IsActive() && Car.Waited > Worst + 20.0f)
				{
					Worst = Car.Waited;
					AddInfo(FString::Printf(TEXT("t=%.0f espera %.0f s carril %d a %.0f de %.0f, siguiente %d, reserva %d, en %s"), Traffic.GetTime(), Car.Waited, Car.Lane, Car.Distance,
						Network.Lanes[Car.Lane].Path.Length(), Car.Next, Car.Reserved, *Traffic.PointBehind(Car, 0.0f).ToCompactString()));
				}
			}
		}
		AddInfo(FString::Printf(TEXT("Semilla %d: espera máxima %.0f s, %d coches han salido, %d rojos saltados, %d solapes, %d personas han cruzado"),
			Seed, Traffic.GetLongestWait(), Traffic.GetFinished(), Traffic.GetRedLightsRun(), Traffic.GetOverlaps(), People.GetCrossed()));
		TestTrue(TEXT("Nadie se queda bloqueado"), Traffic.GetLongestWait() < 120.0f);
		TestEqual(TEXT("Nadie se salta un semáforo"), Traffic.GetRedLightsRun(), 0);
		TestEqual(TEXT("Nadie se sube encima de otro"), Traffic.GetOverlaps(), 0);
		TestTrue(TEXT("El tráfico fluye"), Traffic.GetFinished() > 300);
		TestTrue(TEXT("La gente cruza"), People.GetCrossed() > 50);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrafficPlayerTest, "SevillaDrive.Traffic.StopsForThePlayer", TestFlags)
bool FTrafficPlayerTest::RunTest(const FString& Parameters)
{
	FTrafficNetwork Network;
	FTrafficLane& Lane = Network.Lanes.AddDefaulted_GetRef();
	for (int32 Point = 0; Point <= 100; ++Point)
	{
		Lane.Path.Points.Add(FVector(Point * 200.0, 0.0, 0.0));
	}
	Lane.Path.Measure();
	Lane.Speed = 1200.0f;
	FTrafficSimulation Traffic;
	Traffic.Start(Network, MakeTypes(), 1, 4);
	for (int32 Try = 0; Try < 50 && !Traffic.GetCars()[0].IsActive(); ++Try)
	{
		Traffic.Recycle(FVector::ZeroVector, 0.0f, 9000.0f, Unseen);
	}
	FRoadObstacle Player;
	Player.Location = FVector(15000.0, 50.0, 0.0);
	for (int32 Step = 0; Step < 30 * 40; ++Step)
	{
		Traffic.Step(StepSeconds, MakeArrayView(&Player, 1), {});
	}
	const FTrafficCar& Car = Traffic.GetCars()[0];
	TestTrue(TEXT("Sigue en su carril"), Car.IsActive());
	TestTrue(TEXT("Se para antes del jugador"), Car.Speed < 10.0f && Car.Distance < 15000.0f - Player.HalfLength && Car.Distance > 13500.0f);
	TestTrue(TEXT("Sabe que lo bloquea el jugador"), Car.Blocked > 5.0f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPedestrianDodgeTest, "SevillaDrive.Traffic.PedestriansDodge", TestFlags)
bool FPedestrianDodgeTest::RunTest(const FString& Parameters)
{
	FTrafficNetwork Network;
	FFootpath& Walk = Network.Walks.AddDefaulted_GetRef();
	for (int32 Point = 0; Point <= 100; ++Point)
	{
		Walk.Path.Points.Add(FVector(Point * 200.0, 0.0, 0.0));
	}
	Walk.Path.Measure();
	FTrafficSimulation Traffic;
	Traffic.Start(Network, MakeTypes(), 0, 1);
	for (const float SpeedKmh : { 30.0f, 50.0f, 80.0f })
	{
		FPedestrianSimulation People;
		People.Start(Network, 25, 7);
		People.Scatter(FVector(12000.0, 0.0, 0.0), 8000.0f);
		FRoadObstacle Player;
		Player.Velocity = FVector(SpeedKmh / 0.036f, 0.0, 0.0);
		double Closest = 1e6;
		for (; Player.Location.X < 20000.0; Player.Location += Player.Velocity * StepSeconds)
		{
			People.Step(StepSeconds, Traffic, MakeArrayView(&Player, 1), Open);
			for (const FPedestrian& Person : People.GetPeople())
			{
				if (Person.IsActive() && FMath::Abs(Person.Location.X - Player.Location.X) < Player.HalfLength)
				{
					Closest = FMath::Min(Closest, FMath::Abs(Person.Location.Y) - Player.HalfWidth);
				}
			}
		}
		TestTrue(*FString::Printf(TEXT("Se apartan a %.0f km/h (%d veces, a %.0f cm)"), SpeedKmh, People.GetDodges(), Closest), People.GetDodges() > 5 && Closest > 20.0);
		TestEqual(TEXT("Lo hacen a tiempo"), People.GetPushes(), 0);
	}
	return true;
}

#endif
