#include "Telemetry/DrivingBenchmark.h"
#include "SevillaDrive.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Vehicle/SportsCarPawn.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "RenderTimer.h"

namespace
{
	constexpr float CmToM = 0.01f;
	constexpr float CmsToKmh = 0.036f;
	constexpr double SettleSeconds = 3.0;
	constexpr double RowInterval = 0.05;
	constexpr double DefaultTimeLimit = 120.0;
	constexpr float DefaultDuration = 60.0f;
	constexpr float MinSpeedForSlipKmh = 5.0f;
	constexpr int32 NumWheels = 4;

	float Percentile(TArray<float> Values, float Fraction)
	{
		if (Values.IsEmpty())
		{
			return 0.0f;
		}
		Values.Sort();
		return Values[FMath::Clamp(FMath::CeilToInt32(Fraction * Values.Num()) - 1, 0, Values.Num() - 1)];
	}

	/** Media de la fracción más alta de los valores. */
	float WorstAverage(TArray<float> Values, float Fraction)
	{
		if (Values.IsEmpty())
		{
			return 0.0f;
		}
		Values.Sort(TGreater<float>());
		const int32 Count = FMath::Max(1, FMath::RoundToInt32(Fraction * Values.Num()));
		double Sum = 0.0;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Sum += Values[Index];
		}
		return static_cast<float>(Sum / Count);
	}

	float Average(const TArray<float>& Values)
	{
		double Sum = 0.0;
		for (const float Value : Values)
		{
			Sum += Value;
		}
		return Values.IsEmpty() ? 0.0f : static_cast<float>(Sum / Values.Num());
	}
}

bool UDrivingBenchmark::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Name;
	return FParse::Value(FCommandLine::Get(), TEXT("DrivingTest="), Name) && Super::ShouldCreateSubsystem(Outer);
}

bool UDrivingBenchmark::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game;
}

TStatId UDrivingBenchmark::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UDrivingBenchmark, STATGROUP_Tickables);
}

void UDrivingBenchmark::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	float Duration = DefaultDuration;
	FParse::Value(FCommandLine::Get(), TEXT("DrivingTest="), TestName);
	FParse::Value(FCommandLine::Get(), TEXT("DrivingSeconds="), Duration);
	TimeLimit = DefaultTimeLimit + Duration;
	Scenario = MakeDrivingScenario(TestName, Duration);
	if (!Scenario)
	{
		UE_LOG(LogSevillaDrive, Error, TEXT("Prueba de conducción desconocida: '%s'."), *TestName);
		FPlatformMisc::RequestExitWithStatus(false, 1);
		return;
	}
	Rows.Add(TEXT("t,x,y,z,yaw,kmh,deriva,balanceo,cabeceo,marcha,rpm,gas,freno,direccion,ruedas,f0,f1,f2,f3,s0,s1,s2,s3,ms,gpu_ms"));
}

void UDrivingBenchmark::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	ASportsCarPawn* Car = Controller ? Cast<ASportsCarPawn>(Controller->GetPawn()) : nullptr;
	if (bFinished || !Scenario || !Car)
	{
		return;
	}

	Elapsed += DeltaTime;
	if (Elapsed < SettleSeconds)
	{
		// Un mando conectado no debe competir con el piloto automático.
		Car->DisableInput(Controller);
		LastFrameSeconds = FPlatformTime::Seconds();
		LoadSeconds = LoadSeconds > 0.0 ? LoadSeconds : LastFrameSeconds - GStartTime;
		return;
	}

	RecordFrameTimes();
	const FDrivingSample Sample = TakeSample(*Car, DeltaTime);
	RecordRow(*Car, Sample);
	const bool bTimedOut = Elapsed > TimeLimit;
	if (Scenario->Drive(*Car, Sample) || bTimedOut)
	{
		Finish(bTimedOut);
	}
}

void UDrivingBenchmark::RecordFrameTimes()
{
	const double Now = FPlatformTime::Seconds();
	FrameMs.Add(static_cast<float>((Now - LastFrameSeconds) * 1000.0));
	LastFrameSeconds = Now;
	GameThreadMs.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
	GpuMs.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
}

FDrivingSample UDrivingBenchmark::TakeSample(const ASportsCarPawn& Car, float DeltaTime)
{
	const FVector Velocity = Car.GetMesh()->GetPhysicsLinearVelocity();
	const FVector Local = Car.GetActorTransform().InverseTransformVectorNoScale(Velocity);
	const FVector Location = Car.GetActorLocation() * CmToM;
	const FRotator Rotation = Car.GetActorRotation();
	DistanceM += Velocity.Size2D() * CmToM * DeltaTime;

	FDrivingSample Sample;
	Sample.Time = Elapsed;
	Sample.DistanceM = DistanceM;
	Sample.PositionM = FVector2D(Location);
	Sample.HeightM = static_cast<float>(Location.Z);
	Sample.YawDeg = static_cast<float>(Rotation.Yaw);
	Sample.RollDeg = static_cast<float>(Rotation.Roll);
	Sample.PitchDeg = static_cast<float>(Rotation.Pitch);
	Sample.SpeedKmh = static_cast<float>(Velocity.Size2D()) * CmsToKmh;
	Sample.SlipAngleDeg = Sample.SpeedKmh > MinSpeedForSlipKmh ? FMath::RadiansToDegrees(static_cast<float>(FMath::Atan2(Local.Y, Local.X))) : 0.0f;

	const USportsCarMovementComponent* Movement = Car.GetSportsCarMovement();
	for (int32 Index = 0; Index < Movement->GetNumWheels(); ++Index)
	{
		Sample.WheelsOnGround += Movement->GetWheelState(Index).bInContact ? 1 : 0;
	}
	return Sample;
}

void UDrivingBenchmark::RecordRow(const ASportsCarPawn& Car, const FDrivingSample& Sample)
{
	if (Sample.Time < NextRowTime)
	{
		return;
	}
	NextRowTime = Sample.Time + RowInterval;

	USportsCarMovementComponent* Movement = Car.GetSportsCarMovement();
	FString Row = FString::Printf(TEXT("%.3f,%.2f,%.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%d,%.0f,%.2f,%.2f,%.2f,%d"),
		Sample.Time, Sample.PositionM.X, Sample.PositionM.Y, Sample.HeightM, Sample.YawDeg, Sample.SpeedKmh, Sample.SlipAngleDeg,
		Sample.RollDeg, Sample.PitchDeg, Movement->GetCurrentGear(), Movement->GetEngineRotationSpeed(),
		Movement->GetThrottleInput(), Movement->GetBrakeInput(), Movement->GetSteeringInput(), Sample.WheelsOnGround);
	if (Movement->GetNumWheels() == NumWheels)
	{
		for (int32 Index = 0; Index < NumWheels; ++Index)
		{
			Row += FString::Printf(TEXT(",%.0f"), Movement->GetWheelState(Index).SpringForce);
		}
		for (int32 Index = 0; Index < NumWheels; ++Index)
		{
			Row += FString::Printf(TEXT(",%.1f"), Movement->GetWheelState(Index).SlipMagnitude);
		}
	}
	// El peor fotograma desde la fila anterior.
	float WorstMs = 0.0f;
	for (; RowFrame < FrameMs.Num(); ++RowFrame)
	{
		WorstMs = FMath::Max(WorstMs, FrameMs[RowFrame]);
	}
	Row += FString::Printf(TEXT(",%.2f,%.2f"), WorstMs, GpuMs.Last());
	Rows.Add(MoveTemp(Row));
}

void UDrivingBenchmark::AddFrameMetrics(TMap<FString, double>& Metrics) const
{
	const float AverageMs = Average(FrameMs);
	Metrics.Add(TEXT("fotogramas"), FrameMs.Num());
	Metrics.Add(TEXT("fps_medio"), AverageMs > 0.0f ? 1000.0 / AverageMs : 0.0);
	const float WorstMs = WorstAverage(FrameMs, 0.01f);
	Metrics.Add(TEXT("fps_1_por_ciento_bajo"), WorstMs > 0.0f ? 1000.0 / WorstMs : 0.0);
	Metrics.Add(TEXT("carga_s"), LoadSeconds);
	Metrics.Add(TEXT("fotograma_p99_ms"), Percentile(FrameMs, 0.99f));
	Metrics.Add(TEXT("fotograma_max_ms"), Percentile(FrameMs, 1.0f));
	Metrics.Add(TEXT("hilo_juego_p99_ms"), Percentile(GameThreadMs, 0.99f));
	Metrics.Add(TEXT("gpu_medio_ms"), Average(GpuMs));
	Metrics.Add(TEXT("gpu_p99_ms"), Percentile(GpuMs, 0.99f));
	Metrics.Add(TEXT("ram_mb"), static_cast<double>(FPlatformMemory::GetStats().UsedPhysical) / (1024.0 * 1024.0));
}

void UDrivingBenchmark::Finish(bool bTimedOut)
{
	bFinished = true;

	TMap<FString, double> Metrics;
	Metrics.Add(TEXT("terminada"), bTimedOut ? 0.0 : 1.0);
	Metrics.Add(TEXT("duracion_s"), Elapsed - SettleSeconds);
	Scenario->Report(Metrics);
	AddFrameMetrics(Metrics);

	TArray<FString> Entries;
	for (const TPair<FString, double>& Metric : Metrics)
	{
		Entries.Add(FString::Printf(TEXT("  \"%s\": %.3f"), *Metric.Key, Metric.Value));
	}
	const FString Json = TEXT("{\n") + FString::Join(Entries, TEXT(",\n")) + TEXT("\n}\n");
	const FString BasePath = FPaths::ProjectSavedDir() / TEXT("Mediciones") / TestName;
	const bool bSaved = FFileHelper::SaveStringToFile(Json, *(BasePath + TEXT(".json")))
		&& FFileHelper::SaveStringArrayToFile(Rows, *(BasePath + TEXT(".csv")));
	if (!bSaved)
	{
		UE_LOG(LogSevillaDrive, Error, TEXT("No se pudieron guardar las mediciones en %s."), *BasePath);
	}
	UE_LOG(LogSevillaDrive, Display, TEXT("Prueba %s:\n%s"), *TestName, *Json);
	FPlatformMisc::RequestExitWithStatus(false, bTimedOut || !bSaved ? 1 : 0);
}
