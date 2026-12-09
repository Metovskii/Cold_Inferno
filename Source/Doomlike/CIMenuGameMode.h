#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CIMenuGameMode.generated.h"

class UAudioComponent;
class UCIMainMenuWidget;

/** Game mode of MAP_MainMenu: shows the title screen and plays the menu music. */
UCLASS()
class DOOMLIKE_API ACIMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACIMenuGameMode();

	/** Level opened by "Yeni Oyun". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cold Inferno")
	FString GameMap = TEXT("/Game/Doomlike/Levels/MAP_1");

	virtual void PostLogin(APlayerController* NewPlayer) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void ShowMenu(APlayerController* PC);

	UPROPERTY(Transient)
	TObjectPtr<UCIMainMenuWidget> Menu;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Music;
};
