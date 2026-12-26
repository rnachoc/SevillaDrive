#include "Misc/AutomationTest.h"
#include "Telemetry/AccelerationTimer.h"
#include "Vehicle/SportsCarConfig.h"
#include "Vehicle/VehicleMath.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	const TArray<float> Gears = { 4.0f, 2.6f, 1.9f, 1.5f };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSampleCurveTest, "SevillaDrive.Vehicle.SampleCurve", TestFlags)
bool FSampleCurveTest::RunTest(const FString& Parameters)
{
	const TArray<FVector2D> Curve = { FVector2D(1000, 200), FVector2D(3000, 400) };

	TestEqual(TEXT("Interpola entre puntos"), VehicleMath::SampleCurve(Curve, 2000.0f), 300.0f);
	TestEqual(TEXT("Por debajo usa el primero"), VehicleMath::SampleCurve(Curve, 0.0f), 200.0f);
	TestEqual(TEXT("Por encima usa el último"), VehicleMath::SampleCurve(Curve, 9000.0f), 400.0f);
	TestEqual(TEXT("Una curva vacía da cero"), VehicleMath::SampleCurve({}, 2000.0f), 0.0f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCarSpecTest, "SevillaDrive.Vehicle.CarSpec", TestFlags)
bool FCarSpecTest::RunTest(const FString& Parameters)
{
	const USportsCarConfig& Car = *GetDefault<USportsCarConfig>();

	float PeakPower = 0.0f;
	for (float RPM = Car.IdleRPM; RPM <= Car.MaxRPM; RPM += 50.0f)
	{
		PeakPower = FMath::Max(PeakPower, VehicleMath::HorsepowerAt(VehicleMath::SampleCurve(Car.TorqueCurve, RPM), RPM));
	}
	TestNearlyEqual(TEXT("Potencia máxima en CV"), PeakPower, 525.0f, 10.0f);
	TestEqual(TEXT("Siete marchas"), Car.GearRatios.Num(), 7);
	for (int32 Index = 1; Index < Car.GearRatios.Num(); ++Index)
	{
		TestTrue(TEXT("Cada marcha es más larga que la anterior"), Car.GearRatios[Index] < Car.GearRatios[Index - 1]);
	}
	const float TopRPM = VehicleMath::EngineRPMAtSpeed(290.0f / 3.6f, Car.GearRatios.Last(), Car.FinalRatio, Car.RearAxle.WheelRadius * 0.01f);
	TestTrue(TEXT("La última marcha llega a 290 km/h sin pasar del corte"), TopRPM < Car.MaxRPM);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDecideGearTest, "SevillaDrive.Vehicle.DecideGear", TestFlags)
bool FDecideGearTest::RunTest(const FString& Parameters)
{
	const VehicleMath::FShiftSettings Settings;

	TestEqual(TEXT("A fondo sube en el régimen de cambio"), VehicleMath::DecideGear(1, 8800.0f, 1.0f, Gears, Settings), 2);
	TestEqual(TEXT("A fondo no sube antes"), VehicleMath::DecideGear(1, 7000.0f, 1.0f, Gears, Settings), 1);
	TestEqual(TEXT("Con poco gas sube antes"), VehicleMath::DecideGear(1, 6500.0f, 0.2f, Gears, Settings), 2);
	TestEqual(TEXT("Sin gas mantiene la marcha"), VehicleMath::DecideGear(3, 6500.0f, 0.0f, Gears, Settings), 3);
	TestEqual(TEXT("Baja al caer de vueltas"), VehicleMath::DecideGear(3, 2500.0f, 0.0f, Gears, Settings), 2);
	TestEqual(TEXT("Baja al pisar a fondo"), VehicleMath::DecideGear(3, 5000.0f, 1.0f, Gears, Settings), 2);
	TestEqual(TEXT("No pasa de la última"), VehicleMath::DecideGear(4, 8900.0f, 1.0f, Gears, Settings), 4);
	TestEqual(TEXT("No baja de primera"), VehicleMath::DecideGear(1, 500.0f, 0.0f, Gears, Settings), 1);
	TestEqual(TEXT("No toca la marcha atrás"), VehicleMath::DecideGear(-1, 8900.0f, 1.0f, Gears, Settings), -1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGearHuntingTest, "SevillaDrive.Vehicle.GearHunting", TestFlags)
bool FGearHuntingTest::RunTest(const FString& Parameters)
{
	const USportsCarConfig& Car = *GetDefault<USportsCarConfig>();
	const VehicleMath::FShiftSettings Settings = Car.GetShiftSettings();

	for (const float Throttle : { 0.1f, 0.4f, 0.7f, 1.0f })
	{
		for (int32 Gear = 1; Gear < Car.GearRatios.Num(); ++Gear)
		{
			float RPM = 1000.0f;
			while (VehicleMath::DecideGear(Gear, RPM, Throttle, Car.GearRatios, Settings) <= Gear && RPM < Car.MaxRPM)
			{
				RPM += 10.0f;
			}
			const float RPMAfter = RPM * Car.GearRatios[Gear] / Car.GearRatios[Gear - 1];
			TestEqual(FString::Printf(TEXT("Tras subir a %d con gas %.1f se queda"), Gear + 1, Throttle),
				VehicleMath::DecideGear(Gear + 1, RPMAfter, Throttle, Car.GearRatios, Settings), Gear + 1);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWingModeTest, "SevillaDrive.Vehicle.WingMode", TestFlags)
bool FWingModeTest::RunTest(const FString& Parameters)
{
	using VehicleMath::EWingMode;
	const VehicleMath::FWingSettings Settings;

	TestTrue(TEXT("Frenando rápido hace de freno"), VehicleMath::DecideWingMode(200.0f, 0.0f, 1.0f, 0.0f, Settings) == EWingMode::AirBrake);
	TestTrue(TEXT("Frenando despacio no se abre"), VehicleMath::DecideWingMode(40.0f, 0.0f, 1.0f, 0.0f, Settings) == EWingMode::Downforce);
	TestTrue(TEXT("A fondo en recta reduce resistencia"), VehicleMath::DecideWingMode(220.0f, 1.0f, 0.0f, 0.0f, Settings) == EWingMode::LowDrag);
	TestTrue(TEXT("A fondo girando mantiene apoyo"), VehicleMath::DecideWingMode(220.0f, 1.0f, 0.0f, 0.3f, Settings) == EWingMode::Downforce);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAeroForceTest, "SevillaDrive.Vehicle.AeroForce", TestFlags)
bool FAeroForceTest::RunTest(const FString& Parameters)
{
	const float Slow = VehicleMath::AeroForce(20.0f, 2.0f);

	TestNearlyEqual(TEXT("Valor a 20 m/s"), Slow, 480.0f, 0.1f);
	TestNearlyEqual(TEXT("Crece con el cuadrado de la velocidad"), VehicleMath::AeroForce(40.0f, 2.0f), 4.0f * Slow, 0.1f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRearSteerTest, "SevillaDrive.Vehicle.RearSteer", TestFlags)
bool FRearSteerTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("Despacio gira al contrario"), VehicleMath::RearSteerAngle(1.0f, 20.0f, 1.5f, 50.0f, 90.0f), -1.5f);
	TestEqual(TEXT("Rápido gira igual"), VehicleMath::RearSteerAngle(1.0f, 150.0f, 1.5f, 50.0f, 90.0f), 1.5f);
	TestNearlyEqual(TEXT("A media transición no gira"), VehicleMath::RearSteerAngle(1.0f, 70.0f, 1.5f, 50.0f, 90.0f), 0.0f, 0.001f);
	TestEqual(TEXT("Sigue el signo de la dirección"), VehicleMath::RearSteerAngle(-1.0f, 150.0f, 1.5f, 50.0f, 90.0f), -1.5f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTractionLimitTest, "SevillaDrive.Vehicle.TractionLimit", TestFlags)
bool FTractionLimitTest::RunTest(const FString& Parameters)
{
	const VehicleMath::FTractionSettings Settings;

	TestEqual(TEXT("Con agarre no recorta"), VehicleMath::TractionThrottleLimit(80.0f, 1.5f, 0.2f, Settings), 1.0f);
	TestEqual(TEXT("Muy cruzado corta el gas"), VehicleMath::TractionThrottleLimit(80.0f, 20.0f, 0.0f, Settings), 0.0f);
	TestEqual(TEXT("Igual hacia el otro lado"), VehicleMath::TractionThrottleLimit(80.0f, -20.0f, 0.0f, Settings), 0.0f);
	TestEqual(TEXT("Patinando mucho corta el gas"), VehicleMath::TractionThrottleLimit(80.0f, 0.0f, 8.0f, Settings), 0.0f);
	TestNearlyEqual(TEXT("A medio camino deja medio gas"), VehicleMath::TractionThrottleLimit(80.0f, 4.75f, 0.0f, Settings), 0.5f, 0.001f);
	TestEqual(TEXT("Casi parado ignora la deriva"), VehicleMath::TractionThrottleLimit(5.0f, 40.0f, 0.0f, Settings), 1.0f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCenterOfMassTest, "SevillaDrive.Vehicle.CenterOfMass", TestFlags)
bool FCenterOfMassTest::RunTest(const FString& Parameters)
{
	TestNearlyEqual(TEXT("40/60 queda más cerca del eje trasero"), VehicleMath::CenterOfMassX(150.0f, -100.0f, 0.4f), 0.0f, 0.001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAccelerationTimerTest, "SevillaDrive.Telemetry.AccelerationTimer", TestFlags)
bool FAccelerationTimerTest::RunTest(const FString& Parameters)
{
	FAccelerationTimer Timer;
	double Distance = 0.0;
	double Time = 0.0;
	constexpr double Step = 0.01;

	Timer.Update(Time, 0.0f, Distance, false);
	for (float Speed = 0.0f; Speed < 110.0f; Speed += 0.25f)
	{
		Time += Step;
		Distance += Speed / 3.6 * Step;
		Timer.Update(Time, Speed, Distance, false);
	}
	TestNearlyEqual(TEXT("0-100 a 25 km/h por segundo"), Timer.GetZeroToHundredSeconds().Get(0.0f), 4.0f, 0.05f);
	TestFalse(TEXT("Sin frenar no hay distancia"), Timer.GetBrakingDistanceM().IsSet());

	for (float Speed = 110.0f; Speed >= 0.0f; Speed -= 0.36f)
	{
		Time += Step;
		Distance += Speed / 3.6 * Step;
		Timer.Update(Time, Speed, Distance, true);
	}
	Timer.Update(Time + Step, 0.0f, Distance, true);
	TestNearlyEqual(TEXT("100-0 a 10 m/s2"), Timer.GetBrakingDistanceM().Get(0.0f), 38.58f, 0.5f);
	return true;
}

#endif
