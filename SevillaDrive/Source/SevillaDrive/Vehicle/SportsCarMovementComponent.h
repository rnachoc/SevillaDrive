#pragma once

#include "CoreMinimal.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Vehicle/SportsCarConfig.h"
#include "SportsCarMovementComponent.generated.h"

/** Lo que necesita la simulación. Es una copia: corre en el hilo de física y no toca UObjects. */
struct FSportsCarSimSettings
{
	VehicleMath::FWingSettings Wing;
	VehicleMath::FTractionSettings Traction;
	FWingAero LowDragWing;
	FWingAero DownforceWing;
	FWingAero AirBrakeWing;
	float WingResponse = 6.0f;
	float FrontDownforceShare = 0.4f;
	float MaxRPM = 9000.0f;
	float RearSideSlipModifier = 1.0f;
	float AssistedRearSideSlipModifier = 1.0f;
	float RearSteerMaxAngle = 0.0f;
	float RearSteerOppositeBelow = 50.0f;
	float RearSteerSameAbove = 90.0f;
};

/** Añade a la simulación de Chaos el alerón activo, el eje trasero direccional, el control de tracción y el corte de inyección. */
class FSportsCarSimulation : public UChaosWheeledVehicleSimulation
{
public:
	explicit FSportsCarSimulation(const FSportsCarSimSettings& InSettings);

	virtual void ApplyInput(const FControlInputs& ControlInputs, float DeltaTime) override;
	virtual void ProcessSteering(const FControlInputs& ControlInputs) override;
	virtual void ApplyAerodynamics(float DeltaTime) override;

private:
	const FWingAero& GetTargetWing() const;
	float GetSlipAngle() const;
	float GetTractionLimit() const;

	FSportsCarSimSettings Settings;
	FWingAero CurrentWing;
};

UCLASS(ClassGroup = (Physics), meta = (BlueprintSpawnableComponent))
class SEVILLADRIVE_API USportsCarMovementComponent : public UChaosWheeledVehicleMovementComponent
{
	GENERATED_BODY()

public:
	USportsCarMovementComponent(const FObjectInitializer& ObjectInitializer);

	virtual void OnCreatePhysicsState() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Sube o baja una marcha a mano. No baja si el motor se pasaría de vueltas. */
	void ShiftUp();
	void ShiftDown();

	void ToggleAutomaticGearbox();
	void SetTractionControl(bool bEnabled);

	bool IsGearboxAutomatic() const { return bAutomaticGearbox; }
	bool IsTractionControlOn() const { return bTractionControl; }
	VehicleMath::EWingMode GetWingMode() const;
	const USportsCarConfig& GetConfig() const;

protected:
	virtual TUniquePtr<Chaos::FSimpleWheeledVehicle> CreatePhysicsVehicle() override;

private:
	void ApplyConfig();
	void ApplyDrivetrain(const USportsCarConfig& Car);
	void ApplySteering(const USportsCarConfig& Car);
	void ApplyWheels(const USportsCarConfig& Car);
	void UpdateGearbox(float DeltaTime);
	float GetRoadRPM(int32 Gear) const;

	/** Parámetros del coche. Si falta, se usan los valores iniciales de USportsCarConfig. */
	UPROPERTY(EditAnywhere, Category = "Coche")
	TObjectPtr<USportsCarConfig> Config;

	bool bAutomaticGearbox = true;
	bool bTractionControl = true;
	float TimeSinceShift = 0.0f;
};
