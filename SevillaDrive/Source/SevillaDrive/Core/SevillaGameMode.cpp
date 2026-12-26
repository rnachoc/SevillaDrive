#include "Core/SevillaGameMode.h"
#include "SevillaDrive.h"
#include "Telemetry/DrivingHUD.h"
#include "Vehicle/SportsCarPawn.h"

ASevillaGameMode::ASevillaGameMode()
{
	HUDClass = ADrivingHUD::StaticClass();
}

void ASevillaGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	if (UClass* LoadedClass = CarClass.LoadSynchronous())
	{
		DefaultPawnClass = LoadedClass;
	}
	else
	{
		UE_LOG(LogSevillaDrive, Error, TEXT("No se pudo cargar el coche '%s'. Revisa CarClass en DefaultGame.ini."), *CarClass.ToString());
	}
}
