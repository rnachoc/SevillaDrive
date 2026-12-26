#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Vehicle/VehicleMath.h"
#include "SportsCarConfig.generated.h"

USTRUCT(BlueprintType)
struct FSportsCarAxle
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Rueda", meta = (Units = "cm"))
	float WheelRadius = 34.5f;

	UPROPERTY(EditAnywhere, Category = "Rueda", meta = (Units = "cm"))
	float WheelWidth = 26.8f;

	UPROPERTY(EditAnywhere, Category = "Rueda", meta = (Units = "kg"))
	float WheelMass = 20.0f;

	/** Coeficiente de agarre del neumático. Se multiplica por la fricción de la superficie. */
	UPROPERTY(EditAnywhere, Category = "Neumático")
	float Grip = 1.4f;

	UPROPERTY(EditAnywhere, Category = "Neumático")
	float CorneringStiffness = 1000.0f;

	/** Fracción del agarre lateral que queda cuando la rueda patina. */
	UPROPERTY(EditAnywhere, Category = "Neumático", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float SideSlipModifier = 0.9f;

	UPROPERTY(EditAnywhere, Category = "Suspensión")
	float SpringRate = 250.0f;

	UPROPERTY(EditAnywhere, Category = "Suspensión")
	float SpringPreload = 0.0f;

	UPROPERTY(EditAnywhere, Category = "Suspensión", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float DampingRatio = 0.7f;

	UPROPERTY(EditAnywhere, Category = "Suspensión", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float RollbarScaling = 0.3f;

	UPROPERTY(EditAnywhere, Category = "Suspensión", meta = (Units = "cm"))
	float MaxRaise = 7.0f;

	UPROPERTY(EditAnywhere, Category = "Suspensión", meta = (Units = "cm"))
	float MaxDrop = 7.0f;

	/** Par máximo de freno por rueda (Nm). */
	UPROPERTY(EditAnywhere, Category = "Frenos")
	float BrakeTorque = 3000.0f;

	/** Par del freno de mano por rueda (Nm). */
	UPROPERTY(EditAnywhere, Category = "Frenos")
	float HandbrakeTorque = 0.0f;
};

/** Coeficiente por superficie (m²) de cada posición del alerón. */
USTRUCT(BlueprintType)
struct FWingAero
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	float DragArea = 1.0f;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	float DownforceArea = 1.0f;
};

/** Todos los parámetros del coche. Los valores de aquí son los iniciales; se ajustan en el Data Asset. */
UCLASS(BlueprintType)
class SEVILLADRIVE_API USportsCarConfig : public UDataAsset
{
	GENERATED_BODY()

public:
	USportsCarConfig();

	UPROPERTY(EditAnywhere, Category = "Chasis", meta = (Units = "kg"))
	float Mass = 1450.0f;

	UPROPERTY(EditAnywhere, Category = "Chasis", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FrontWeightFraction = 0.4f;

	/** Altura del centro de masas sobre el eje de las ruedas. */
	UPROPERTY(EditAnywhere, Category = "Chasis", meta = (Units = "cm"))
	float CenterOfMassAboveAxle = 10.5f;

	/** Curva de par: X = rpm, Y = Nm. */
	UPROPERTY(EditAnywhere, Category = "Motor")
	TArray<FVector2D> TorqueCurve;

	UPROPERTY(EditAnywhere, Category = "Motor")
	float MaxRPM = 9000.0f;

	UPROPERTY(EditAnywhere, Category = "Motor")
	float IdleRPM = 1000.0f;

	UPROPERTY(EditAnywhere, Category = "Motor")
	float EngineBrakeEffect = 0.05f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	TArray<float> GearRatios;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float ReverseRatio = 3.4f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float FinalRatio = 3.614f;

	UPROPERTY(EditAnywhere, Category = "Transmisión", meta = (Units = "s"))
	float GearChangeTime = 0.06f;

	/** Tiempo mínimo entre dos cambios automáticos. */
	UPROPERTY(EditAnywhere, Category = "Transmisión", meta = (Units = "s"))
	float MinTimeBetweenShifts = 0.35f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float TransmissionEfficiency = 0.92f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float UpshiftRPM = 8700.0f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float CruiseUpshiftRPM = 5500.0f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float DownshiftRPM = 3000.0f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float KickdownRPM = 6000.0f;

	UPROPERTY(EditAnywhere, Category = "Transmisión")
	float MaxRPMAfterDownshift = 8200.0f;

	UPROPERTY(EditAnywhere, Category = "Dirección", meta = (Units = "deg"))
	float MaxSteerAngle = 34.0f;

	/** Dirección disponible según la velocidad: X = km/h, Y = fracción del ángulo máximo. */
	UPROPERTY(EditAnywhere, Category = "Dirección")
	TArray<FVector2D> SteeringVsSpeed;

	UPROPERTY(EditAnywhere, Category = "Dirección")
	float SteeringRiseRate = 3.0f;

	UPROPERTY(EditAnywhere, Category = "Dirección")
	float SteeringFallRate = 6.0f;

	UPROPERTY(EditAnywhere, Category = "Dirección", meta = (Units = "deg"))
	float RearSteerMaxAngle = 1.5f;

	UPROPERTY(EditAnywhere, Category = "Dirección", meta = (Units = "km/h"))
	float RearSteerOppositeBelow = 50.0f;

	UPROPERTY(EditAnywhere, Category = "Dirección", meta = (Units = "km/h"))
	float RearSteerSameAbove = 90.0f;

	UPROPERTY(EditAnywhere, Category = "Ejes")
	FSportsCarAxle FrontAxle;

	UPROPERTY(EditAnywhere, Category = "Ejes")
	FSportsCarAxle RearAxle;

	/** Con el control de tracción activado sustituye a RearAxle.SideSlipModifier. Es una ayuda de conducción, no física real. */
	UPROPERTY(EditAnywhere, Category = "Ejes", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float AssistedRearSideSlipModifier = 0.9f;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	FWingAero LowDragWing;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	FWingAero DownforceWing;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	FWingAero AirBrakeWing;

	/** Parte del apoyo que va al eje delantero. */
	UPROPERTY(EditAnywhere, Category = "Aerodinámica", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FrontDownforceShare = 0.38f;

	/** Rapidez con la que el alerón cambia de posición (1/s). */
	UPROPERTY(EditAnywhere, Category = "Aerodinámica")
	float WingResponse = 6.0f;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica", meta = (Units = "km/h"))
	float WingDeploySpeed = 80.0f;

	UPROPERTY(EditAnywhere, Category = "Aerodinámica", meta = (Units = "km/h"))
	float WingLowDragSpeed = 180.0f;

	VehicleMath::FShiftSettings GetShiftSettings() const;
	VehicleMath::FWingSettings GetWingSettings() const;
	const FWingAero& GetWingAero(VehicleMath::EWingMode Mode) const;
};
