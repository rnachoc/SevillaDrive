#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Telemetry/AccelerationTimer.h"
#include "DrivingHUD.generated.h"

class ASportsCarPawn;

/** Telemetría en pantalla y créditos. */
UCLASS()
class SEVILLADRIVE_API ADrivingHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void DrawHUD() override;

private:
	void DrawSpeedPanel(const ASportsCarPawn& Car, float Scale);
	void DrawPedals(ASportsCarPawn& Car, float Scale);
	void DrawTimes(const ASportsCarPawn& Car, float Scale);
	void DrawNotice(float Scale);
	void DrawCredits(float Scale);
	void ToggleCredits();
	void DrawBar(float X, float Y, float Width, float Height, float Fraction, const FLinearColor& Color);

	FAccelerationTimer Timer;
	double DistanceM = 0.0;
	float SmoothedFrameMs = 16.6f;
	bool bUsesMapData = false;
	bool bShowCredits = false;
};
