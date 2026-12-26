#include "Vehicle/SportsCarConfig.h"

USportsCarConfig::USportsCarConfig()
{
	// Por debajo de 3000 rpm el par es el que entrega el embrague patinando en la salida.
	TorqueCurve = {
		FVector2D(0.0, 380.0), FVector2D(2000.0, 385.0), FVector2D(4000.0, 415.0),
		FVector2D(6300.0, 465.0), FVector2D(8500.0, 434.0), FVector2D(9000.0, 400.0)
	};
	GearRatios = { 3.91f, 2.51f, 1.90f, 1.53f, 1.305f, 1.167f, 1.05f };
	SteeringVsSpeed = {
		FVector2D(0.0, 1.0), FVector2D(50.0, 0.7), FVector2D(100.0, 0.36),
		FVector2D(160.0, 0.2), FVector2D(300.0, 0.1)
	};

	FrontAxle.Grip = 1.17f;
	// Con más rigidez delantera que trasera el coche sobrevira y serpentea por encima de 150 km/h.
	FrontAxle.CorneringStiffness = 700.0f;
	FrontAxle.SpringRate = 550.0f;
	FrontAxle.BrakeTorque = 4200.0f;

	RearAxle.WheelRadius = 40.0f;
	RearAxle.WheelWidth = 36.0f;
	RearAxle.WheelMass = 23.0f;
	RearAxle.Grip = 1.25f;
	RearAxle.SideSlipModifier = 0.6f;
	RearAxle.SpringRate = 900.0f;
	RearAxle.BrakeTorque = 2600.0f;
	RearAxle.HandbrakeTorque = 5000.0f;

	LowDragWing.DragArea = 0.92f;
	LowDragWing.DownforceArea = 1.1f;
	DownforceWing.DragArea = 1.05f;
	DownforceWing.DownforceArea = 2.2f;
	AirBrakeWing.DragArea = 1.5f;
	AirBrakeWing.DownforceArea = 2.7f;
}

VehicleMath::FShiftSettings USportsCarConfig::GetShiftSettings() const
{
	VehicleMath::FShiftSettings Settings;
	Settings.UpshiftRPM = UpshiftRPM;
	Settings.CruiseUpshiftRPM = CruiseUpshiftRPM;
	Settings.DownshiftRPM = DownshiftRPM;
	Settings.KickdownRPM = KickdownRPM;
	Settings.MaxRPMAfterDownshift = MaxRPMAfterDownshift;
	return Settings;
}

VehicleMath::FWingSettings USportsCarConfig::GetWingSettings() const
{
	VehicleMath::FWingSettings Settings;
	Settings.DeploySpeedKmh = WingDeploySpeed;
	Settings.LowDragSpeedKmh = WingLowDragSpeed;
	return Settings;
}

const FWingAero& USportsCarConfig::GetWingAero(VehicleMath::EWingMode Mode) const
{
	switch (Mode)
	{
	case VehicleMath::EWingMode::LowDrag:
		return LowDragWing;
	case VehicleMath::EWingMode::AirBrake:
		return AirBrakeWing;
	default:
		return DownforceWing;
	}
}
