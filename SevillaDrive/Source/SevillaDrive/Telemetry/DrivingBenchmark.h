#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Telemetry/DrivingScenarios.h"
#include "DrivingBenchmark.generated.h"

/**
 * Ejecuta una prueba de conducción y cierra el juego. Solo existe si se arranca con
 * -DrivingTest=<prueba> [-DrivingSeconds=<s>]. Deja los resultados en Saved/Mediciones.
 */
UCLASS()
class SEVILLADRIVE_API UDrivingBenchmark : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	FDrivingSample TakeSample(const ASportsCarPawn& Car, float DeltaTime);
	void RecordRow(const ASportsCarPawn& Car, const FDrivingSample& Sample);
	void RecordFrameTimes();
	void AddFrameMetrics(TMap<FString, double>& Metrics) const;
	void Finish(bool bTimedOut);

	FString TestName;
	TUniquePtr<IDrivingScenario> Scenario;
	TArray<FString> Rows;
	TArray<float> FrameMs;
	TArray<float> GameThreadMs;
	TArray<float> GpuMs;
	double Elapsed = 0.0;
	double DistanceM = 0.0;
	double LastFrameSeconds = 0.0;
	/** Del arranque del proceso al primer fotograma con el coche en la pista. */
	double LoadSeconds = 0.0;
	int32 RowFrame = 0;
	double NextRowTime = 0.0;
	double TimeLimit = 0.0;
	bool bFinished = false;
};
