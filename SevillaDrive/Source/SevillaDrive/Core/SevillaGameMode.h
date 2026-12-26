#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "SevillaGameMode.generated.h"

class ASportsCarPawn;

/** Modo de juego. El coche se elige en DefaultGame.ini para no cargar assets desde el código. */
UCLASS(Config = Game)
class SEVILLADRIVE_API ASevillaGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ASevillaGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;

private:
	UPROPERTY(Config)
	TSoftClassPtr<ASportsCarPawn> CarClass;
};
