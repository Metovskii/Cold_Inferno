#include "CIMenuGameMode.h"
#include "CIPortal.h"
#include "CIProgress.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "UI/CIMainMenuWidget.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

ACIMenuGameMode::ACIMenuGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	bStartPlayersAsSpectators = true;
}

void ACIMenuGameMode::BeginPlay()
{
	Super::BeginPlay();
	ACIPortal::ClearCheckpoint();
	UCISaveSlot::SetActive(nullptr);  // progress was saved when the player left the game
	ShowMenu(GetWorld()->GetFirstPlayerController());
}

void ACIMenuGameMode::PostLogin(APlayerController* NewPlayer)
{
	Super::PostLogin(NewPlayer);
	if (HasActorBegunPlay())
	{
		ShowMenu(NewPlayer);
	}
}

void ACIMenuGameMode::ShowMenu(APlayerController* PC)
{
	if (!PC || Menu)
	{
		return;
	}
	Menu = CreateWidget<UCIMainMenuWidget>(PC, UCIMainMenuWidget::StaticClass());
	if (!Menu)
	{
		return;
	}
	Menu->GameMap = GameMap;
	Menu->AddToViewport(0);

	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu->TakeWidget());
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
}

void ACIMenuGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
}
