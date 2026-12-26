#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "SportsCarPawn.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class USpringArmComponent;
class USportsCarMovementComponent;
class USceneComponent;
class UStaticMeshComponent;
struct FInputActionValue;

/** Coche del jugador: malla, cámaras y controles. La física está en USportsCarMovementComponent. */
UCLASS(Abstract)
class SEVILLADRIVE_API ASportsCarPawn : public AWheeledVehiclePawn
{
	GENERATED_BODY()

public:
	ASportsCarPawn(const FObjectInitializer& ObjectInitializer);

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PawnClientRestart() override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	/** Al caer al río o fuera del mapa vuelve a la salida. */
	virtual void FellOutOfWorld(const UDamageType& DamageType) override;

	USportsCarMovementComponent* GetSportsCarMovement() const { return SportsCarMovement; }
	const TArray<TObjectPtr<UStaticMeshComponent>>& GetWheelMeshes() const { return WheelMeshes; }
	const TArray<TObjectPtr<USceneComponent>>& GetWheelHubs() const { return WheelHubs; }

	void SetSteering(float Value);
	void SetThrottle(float Value);
	void SetBrake(float Value);
	void SetHandbrake(bool bEnabled);

	/** Coloca el coche parado en una posición. */
	void PlaceAt(const FTransform& Transform);

	void ToggleCamera();

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Coche")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	/** Capó, maletero, puertas, cristales e interior: una malla por pieza. El componente termina en el nombre de la suya. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Coche")
	TArray<TObjectPtr<UStaticMeshComponent>> PanelMeshes;

	/** Bujes: suben con la suspensión y giran con la dirección. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Coche")
	TArray<TObjectPtr<USceneComponent>> WheelHubs;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Coche")
	TArray<TObjectPtr<UStaticMeshComponent>> WheelMeshes;

	/** Pinzas de freno: van con el buje, pero no ruedan. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Coche")
	TArray<TObjectPtr<UStaticMeshComponent>> CaliperMeshes;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Cámara")
	TObjectPtr<USpringArmComponent> ChaseArm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Cámara")
	TObjectPtr<UCameraComponent> ChaseCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Cámara")
	TObjectPtr<UCameraComponent> BonnetCamera;

	/** Apertura de la cámara de persecución parado y a velocidad máxima. */
	UPROPERTY(EditAnywhere, Category = "Cámara")
	FVector2D ChaseFieldOfView = FVector2D(80.0, 100.0);

	UPROPERTY(EditAnywhere, Category = "Cámara", meta = (Units = "km/h"))
	float FullFieldOfViewSpeed = 280.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TArray<TObjectPtr<UInputMappingContext>> InputContexts;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> SteeringAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ThrottleAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> BrakeAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> HandbrakeAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> LookAroundAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ToggleCameraAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ResetAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ShiftUpAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ShiftDownAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ToggleGearboxAction;

	UPROPERTY(EditDefaultsOnly, Category = "Controles")
	TObjectPtr<UInputAction> ToggleTractionAction;

private:
	void OnSteering(const FInputActionValue& Value);
	void OnThrottle(const FInputActionValue& Value);
	void OnBrake(const FInputActionValue& Value);
	void OnHandbrakePressed();
	void OnHandbrakeReleased();
	void OnLookAround(const FInputActionValue& Value);
	void OnReset();
	void OnShiftUp();
	void OnShiftDown();
	void OnToggleGearbox();
	void OnToggleTraction();

	void AddWheel(const TCHAR* Corner);
	/** Añade las piezas de /Game/Cars/Local si existen. Son propias de cada copia y no se publican. */
	void AddLocalParts();
	void UpdateWheels();
	void UpdateChaseCamera(float DeltaTime);

	FTransform StartTransform;

	UPROPERTY(Transient)
	TObjectPtr<USportsCarMovementComponent> SportsCarMovement;
};
