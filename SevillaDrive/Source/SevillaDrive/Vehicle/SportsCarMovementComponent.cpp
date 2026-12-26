#include "Vehicle/SportsCarMovementComponent.h"
#include "SevillaDrive.h"
#include "Vehicle/SportsCarWheels.h"

namespace
{
	constexpr float CmToM = 0.01f;
	constexpr float MsToKmh = 3.6f;
	constexpr float KmhToMph = 0.621371f;
	constexpr float NewtonToUnreal = 100.0f;
	constexpr int32 NumWheels = 4;
	constexpr int32 FirstRearWheel = 2;
	constexpr int32 RearLeftWheel = 2;
}

FSportsCarSimulation::FSportsCarSimulation(const FSportsCarSimSettings& InSettings)
	: Settings(InSettings)
	, CurrentWing(InSettings.DownforceWing)
{
}

void FSportsCarSimulation::ApplyInput(const FControlInputs& ControlInputs, float DeltaTime)
{
	UChaosWheeledVehicleSimulation::ApplyInput(ControlInputs, DeltaTime);

	if (PVehicle->Wheels.Num() != NumWheels || !PVehicle->HasEngine() || !PVehicle->HasTransmission())
	{
		return;
	}

	const bool bAssisted = PVehicle->GetWheel(RearLeftWheel).TractionControlEnabled;
	for (int32 Index = FirstRearWheel; Index < NumWheels; ++Index)
	{
		PVehicle->GetWheel(Index).AccessSetup().SideSlipModifier = bAssisted ? Settings.AssistedRearSideSlipModifier : Settings.RearSideSlipModifier;
	}

	const float DrivenWheelRPM = 0.5f * (PVehicle->GetWheel(RearLeftWheel).GetWheelRPM() + PVehicle->GetWheel(RearLeftWheel + 1).GetWheelRPM());
	if (FMath::Abs(PVehicle->GetTransmission().GetEngineRPMFromWheelRPM(DrivenWheelRPM)) >= Settings.MaxRPM)
	{
		PVehicle->GetEngine().SetThrottle(0.0f);
	}
	else if (bAssisted)
	{
		PVehicle->GetEngine().SetThrottle(FMath::Min(ControlInputs.ThrottleInput, GetTractionLimit()));
	}
}

float FSportsCarSimulation::GetSlipAngle() const
{
	const FVector& Velocity = VehicleState.VehicleLocalVelocity;
	return FMath::RadiansToDegrees(static_cast<float>(FMath::Atan2(Velocity.Y, FMath::Abs(Velocity.X))));
}

float FSportsCarSimulation::GetTractionLimit() const
{
	const float SpeedKmh = static_cast<float>(VehicleState.VehicleLocalVelocity.Size2D()) * CmToM * MsToKmh;
	const float Wheelspin = FMath::Max(FMath::Abs(PVehicle->GetWheel(RearLeftWheel).GetSlipMagnitude()), FMath::Abs(PVehicle->GetWheel(RearLeftWheel + 1).GetSlipMagnitude())) * CmToM;
	return VehicleMath::TractionThrottleLimit(SpeedKmh, GetSlipAngle(), Wheelspin, Settings.Traction);
}

void FSportsCarSimulation::ProcessSteering(const FControlInputs& ControlInputs)
{
	UChaosWheeledVehicleSimulation::ProcessSteering(ControlInputs);

	if (PVehicle->Wheels.Num() != NumWheels)
	{
		return;
	}

	const float MaxFrontAngle = PVehicle->GetWheel(0).MaxSteeringAngle;
	const float FrontAngle = 0.5f * (PVehicle->GetWheel(0).GetSteeringAngle() + PVehicle->GetWheel(1).GetSteeringAngle());
	const float FrontRatio = MaxFrontAngle > 0.0f ? FrontAngle / MaxFrontAngle : 0.0f;
	const float SpeedKmh = FMath::Abs(VehicleState.ForwardSpeed) * CmToM * MsToKmh;
	const float RearAngle = VehicleMath::RearSteerAngle(FrontRatio, SpeedKmh, Settings.RearSteerMaxAngle, Settings.RearSteerOppositeBelow, Settings.RearSteerSameAbove);
	for (int32 Index = FirstRearWheel; Index < NumWheels; ++Index)
	{
		PVehicle->GetWheel(Index).SetSteeringAngle(RearAngle);
	}
}

const FWingAero& FSportsCarSimulation::GetTargetWing() const
{
	const float SpeedKmh = VehicleState.ForwardSpeed * CmToM * MsToKmh;
	switch (VehicleMath::DecideWingMode(SpeedKmh, VehicleInputs.ThrottleInput, VehicleInputs.BrakeInput, VehicleInputs.SteeringInput, Settings.Wing))
	{
	case VehicleMath::EWingMode::LowDrag:
		return Settings.LowDragWing;
	case VehicleMath::EWingMode::AirBrake:
		return Settings.AirBrakeWing;
	default:
		return Settings.DownforceWing;
	}
}

void FSportsCarSimulation::ApplyAerodynamics(float DeltaTime)
{
	if (PVehicle->Suspension.Num() != NumWheels)
	{
		return;
	}

	const FWingAero& Target = GetTargetWing();
	CurrentWing.DragArea = FMath::FInterpTo(CurrentWing.DragArea, Target.DragArea, DeltaTime, Settings.WingResponse);
	CurrentWing.DownforceArea = FMath::FInterpTo(CurrentWing.DownforceArea, Target.DownforceArea, DeltaTime, Settings.WingResponse);

	const float SpeedMs = static_cast<float>(VehicleState.VehicleWorldVelocity.Size()) * CmToM;
	const float Drag = VehicleMath::AeroForce(SpeedMs, CurrentWing.DragArea) * NewtonToUnreal;
	const float Downforce = VehicleMath::AeroForce(FMath::Abs(VehicleState.ForwardSpeed) * CmToM, CurrentWing.DownforceArea) * NewtonToUnreal;

	AddForce(-VehicleState.VehicleWorldVelocity.GetSafeNormal() * Drag);

	const FTransform& Transform = VehicleState.VehicleWorldTransform;
	const FVector FrontAxle = 0.5 * (PVehicle->GetSuspension(0).GetLocalRestingPosition() + PVehicle->GetSuspension(1).GetLocalRestingPosition());
	const FVector RearAxle = 0.5 * (PVehicle->GetSuspension(2).GetLocalRestingPosition() + PVehicle->GetSuspension(3).GetLocalRestingPosition());
	const FVector Down = -VehicleState.VehicleUpAxis;
	AddForceAtPosition(Down * Downforce * Settings.FrontDownforceShare, Transform.TransformPosition(FrontAxle));
	AddForceAtPosition(Down * Downforce * (1.0f - Settings.FrontDownforceShare), Transform.TransformPosition(RearAxle));
}

USportsCarMovementComponent::USportsCarMovementComponent(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	bReverseAsBrake = true;
	bThrottleAsBrake = true;
	bLegacyWheelFrictionPosition = false;

	// La resistencia y el apoyo los calcula FSportsCarSimulation.
	DragCoefficient = 0.0f;
	DownforceCoefficient = 0.0f;

	const FName Bones[NumWheels] = { TEXT("Phys_Wheel_FL"), TEXT("Phys_Wheel_FR"), TEXT("Phys_Wheel_BL"), TEXT("Phys_Wheel_BR") };
	WheelSetups.SetNum(NumWheels);
	for (int32 Index = 0; Index < NumWheels; ++Index)
	{
		WheelSetups[Index].WheelClass = Index < FirstRearWheel ? USportsCarFrontWheel::StaticClass() : USportsCarRearWheel::StaticClass();
		WheelSetups[Index].BoneName = Bones[Index];
	}
}

const USportsCarConfig& USportsCarMovementComponent::GetConfig() const
{
	return Config ? *Config : *GetDefault<USportsCarConfig>();
}

void USportsCarMovementComponent::OnCreatePhysicsState()
{
	if (const UWorld* World = GetWorld(); World && World->IsGameWorld())
	{
		if (!Config)
		{
			UE_LOG(LogSevillaDrive, Warning, TEXT("%s no tiene USportsCarConfig: se usan los valores iniciales."), *GetPathName());
		}
		ApplyConfig();
	}
	Super::OnCreatePhysicsState();
}

void USportsCarMovementComponent::ApplyConfig()
{
	const USportsCarConfig& Car = GetConfig();

	Mass = Car.Mass;
	const FVector FrontAxle = LocateBoneOffset(WheelSetups[0].BoneName, FVector::ZeroVector);
	const FVector RearAxle = LocateBoneOffset(WheelSetups[FirstRearWheel].BoneName, FVector::ZeroVector);
	bEnableCenterOfMassOverride = true;
	CenterOfMassOverride = FVector(
		VehicleMath::CenterOfMassX(static_cast<float>(FrontAxle.X), static_cast<float>(RearAxle.X), Car.FrontWeightFraction),
		0.0,
		0.5 * (FrontAxle.Z + RearAxle.Z) + Car.CenterOfMassAboveAxle);

	ApplyDrivetrain(Car);
	ApplySteering(Car);
	ApplyWheels(Car);
}

void USportsCarMovementComponent::ApplyDrivetrain(const USportsCarConfig& Car)
{
	FRichCurve& Torque = *EngineSetup.TorqueCurve.GetRichCurve();
	Torque.Reset();
	float PeakTorque = 0.0f;
	for (const FVector2D& Point : Car.TorqueCurve)
	{
		Torque.AddKey(static_cast<float>(Point.X), static_cast<float>(Point.Y));
		PeakTorque = FMath::Max(PeakTorque, static_cast<float>(Point.Y));
	}
	EngineSetup.MaxTorque = PeakTorque;
	EngineSetup.MaxRPM = Car.MaxRPM;
	EngineSetup.EngineIdleRPM = Car.IdleRPM;
	EngineSetup.EngineBrakeEffect = Car.EngineBrakeEffect;

	DifferentialSetup.DifferentialType = EVehicleDifferential::RearWheelDrive;

	// El cambio automático lo decide UpdateGearbox, no Chaos.
	TransmissionSetup.bUseAutomaticGears = false;
	TransmissionSetup.bUseAutoReverse = true;
	TransmissionSetup.ForwardGearRatios = Car.GearRatios;
	TransmissionSetup.ReverseGearRatios = { Car.ReverseRatio };
	TransmissionSetup.FinalRatio = Car.FinalRatio;
	TransmissionSetup.GearChangeTime = Car.GearChangeTime;
	TransmissionSetup.TransmissionEfficiency = Car.TransmissionEfficiency;
}

void USportsCarMovementComponent::ApplySteering(const USportsCarConfig& Car)
{
	SteeringSetup.SteeringType = ESteeringType::Ackermann;
	FRichCurve& Curve = *SteeringSetup.SteeringCurve.GetRichCurve();
	Curve.Reset();
	for (const FVector2D& Point : Car.SteeringVsSpeed)
	{
		Curve.AddKey(static_cast<float>(Point.X) * KmhToMph, static_cast<float>(Point.Y));
	}
	SteeringInputRate.RiseRate = Car.SteeringRiseRate;
	SteeringInputRate.FallRate = Car.SteeringFallRate;
}

void USportsCarMovementComponent::ApplyWheels(const USportsCarConfig& Car)
{
	// Chaos simula con el objeto por defecto de la clase de rueda, no con las instancias de Wheels.
	// Dos coches con distinta configuración necesitan clases de rueda distintas.
	for (int32 Index = 0; Index < WheelSetups.Num(); ++Index)
	{
		USportsCarWheel* Wheel = CastChecked<USportsCarWheel>(WheelSetups[Index].WheelClass.GetDefaultObject());
		const bool bFront = Index < FirstRearWheel;
		Wheel->ApplyAxle(bFront ? Car.FrontAxle : Car.RearAxle);
		Wheel->MaxSteerAngle = bFront ? Car.MaxSteerAngle : 0.0f;
	}
}

TUniquePtr<Chaos::FSimpleWheeledVehicle> USportsCarMovementComponent::CreatePhysicsVehicle()
{
	const USportsCarConfig& Car = GetConfig();
	FSportsCarSimSettings Settings;
	Settings.Wing = Car.GetWingSettings();
	Settings.LowDragWing = Car.LowDragWing;
	Settings.DownforceWing = Car.DownforceWing;
	Settings.AirBrakeWing = Car.AirBrakeWing;
	Settings.WingResponse = Car.WingResponse;
	Settings.FrontDownforceShare = Car.FrontDownforceShare;
	Settings.MaxRPM = Car.MaxRPM;
	Settings.RearSideSlipModifier = Car.RearAxle.SideSlipModifier;
	Settings.AssistedRearSideSlipModifier = Car.AssistedRearSideSlipModifier;
	Settings.RearSteerMaxAngle = Car.RearSteerMaxAngle;
	Settings.RearSteerOppositeBelow = Car.RearSteerOppositeBelow;
	Settings.RearSteerSameAbove = Car.RearSteerSameAbove;
	VehicleSimulationPT = MakeUnique<FSportsCarSimulation>(Settings);

	return UChaosVehicleMovementComponent::CreatePhysicsVehicle();
}

void USportsCarMovementComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UpdateGearbox(DeltaTime);
}

float USportsCarMovementComponent::GetRoadRPM(int32 Gear) const
{
	const USportsCarConfig& Car = GetConfig();
	if (!Car.GearRatios.IsValidIndex(Gear - 1))
	{
		return 0.0f;
	}
	return VehicleMath::EngineRPMAtSpeed(FMath::Abs(GetForwardSpeed()) * CmToM, Car.GearRatios[Gear - 1], Car.FinalRatio, Car.RearAxle.WheelRadius * CmToM);
}

void USportsCarMovementComponent::UpdateGearbox(float DeltaTime)
{
	TimeSinceShift += DeltaTime;
	const int32 Gear = GetCurrentGear();
	const USportsCarConfig& Car = GetConfig();
	if (!bAutomaticGearbox || Gear < 1 || Gear != GetTargetGear() || TimeSinceShift < Car.MinTimeBetweenShifts)
	{
		return;
	}

	const int32 WantedGear = VehicleMath::DecideGear(Gear, GetRoadRPM(Gear), GetThrottleInput(), Car.GearRatios, Car.GetShiftSettings());
	if (WantedGear != Gear)
	{
		SetTargetGear(WantedGear, false);
		TimeSinceShift = 0.0f;
	}
}

void USportsCarMovementComponent::ShiftUp()
{
	const int32 Gear = GetTargetGear();
	if (Gear < 1 || Gear >= GetConfig().GearRatios.Num())
	{
		return;
	}
	bAutomaticGearbox = false;
	SetTargetGear(Gear + 1, false);
}

void USportsCarMovementComponent::ShiftDown()
{
	const USportsCarConfig& Car = GetConfig();
	const int32 Gear = GetTargetGear();
	if (Gear <= 1 || VehicleMath::RPMAfterDownshift(Gear, GetRoadRPM(Gear), Car.GearRatios) > Car.MaxRPM)
	{
		return;
	}
	bAutomaticGearbox = false;
	SetTargetGear(Gear - 1, false);
}

void USportsCarMovementComponent::ToggleAutomaticGearbox()
{
	bAutomaticGearbox = !bAutomaticGearbox;
}

void USportsCarMovementComponent::SetTractionControl(bool bEnabled)
{
	bTractionControl = bEnabled;
	for (int32 Index = FirstRearWheel; Index < NumWheels; ++Index)
	{
		SetTractionControlEnabled(Index, bEnabled);
	}
}

VehicleMath::EWingMode USportsCarMovementComponent::GetWingMode() const
{
	const float SpeedKmh = GetForwardSpeed() * CmToM * MsToKmh;
	return VehicleMath::DecideWingMode(SpeedKmh, ThrottleInput, BrakeInput, SteeringInput, GetConfig().GetWingSettings());
}
