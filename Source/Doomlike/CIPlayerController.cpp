#include "CIPlayerController.h"
#include "CIAssets.h"
#include "CIEnemyAudioComponent.h"
#include "CIGameSettings.h"
#include "CIHealthComponent.h"
#include "CIWeaponComponent.h"
#include "UI/CIHUDWidget.h"
#include "UI/CIPauseMenuWidget.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "TimerManager.h"

ACIPlayerController::ACIPlayerController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

void ACIPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalPlayerController())
	{
		return;
	}

	BuildInput();

	SetInputMode(FInputModeGameOnly());
	SetShowMouseCursor(false);

	HUDWidget = CreateWidget<UCIHUDWidget>(this, UCIHUDWidget::StaticClass());
	if (HUDWidget)
	{
		HUDWidget->AddToViewport(5);
	}

	AmbientMusic = UGameplayStatics::CreateSound2D(this, CIAssets::Sound(TEXT("M_Ambient_Loop")), 1.0f, 1.0f, 0.0f, nullptr, false, false);
	CombatMusic = UGameplayStatics::CreateSound2D(this, CIAssets::Sound(TEXT("M_Combat_Loop")), 0.001f, 1.0f, 0.0f, nullptr, false, false);
	for (UAudioComponent* Music : { AmbientMusic.Get(), CombatMusic.Get() })
	{
		if (Music)
		{
			Music->bIsUISound = true;
			Music->Play();
		}
	}

	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AttachEnemyAudio(*It);
	}
	SpawnHandle = GetWorld()->AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &ACIPlayerController::OnActorSpawned));

	ApplyUserSettings();
}

void ACIPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->RemoveOnActorSpawnedHandler(SpawnHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void ACIPlayerController::BuildInput()
{
	auto MakeAction = [this](const TCHAR* Name, bool bWhenPaused = false)
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = EInputActionValueType::Boolean;
		Action->bTriggerWhenPaused = bWhenPaused;
		return Action;
	};

	InputContext = NewObject<UInputMappingContext>(this, TEXT("CI_Context"));
	FireAction = MakeAction(TEXT("CI_Fire"));
	NextAction = MakeAction(TEXT("CI_NextWeapon"));
	PrevAction = MakeAction(TEXT("CI_PrevWeapon"));
	PauseAction = MakeAction(TEXT("CI_Pause"), true);

	InputContext->MapKey(FireAction, EKeys::LeftMouseButton);
	InputContext->MapKey(NextAction, EKeys::MouseScrollUp);
	InputContext->MapKey(PrevAction, EKeys::MouseScrollDown);
	InputContext->MapKey(PauseAction, EKeys::Escape);
	InputContext->MapKey(PauseAction, EKeys::P);

	const FKey SlotKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five };
	SlotActions.Reset();
	for (int32 i = 0; i < 5; ++i)
	{
		UInputAction* Slot = MakeAction(*FString::Printf(TEXT("CI_Slot%d"), i + 1));
		InputContext->MapKey(Slot, SlotKeys[i]);
		SlotActions.Add(Slot);
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		// Higher priority than the project's IMC_Default, so the left mouse button fires these weapons.
		Subsystem->AddMappingContext(InputContext, 10);
	}

	CIInput = NewObject<UEnhancedInputComponent>(this, TEXT("CI_Input"));
	CIInput->RegisterComponent();
	CIInput->BindAction(FireAction, ETriggerEvent::Started, this, &ACIPlayerController::OnFireStarted);
	CIInput->BindAction(FireAction, ETriggerEvent::Completed, this, &ACIPlayerController::OnFireStopped);
	CIInput->BindAction(NextAction, ETriggerEvent::Started, this, &ACIPlayerController::OnNextWeapon);
	CIInput->BindAction(PrevAction, ETriggerEvent::Started, this, &ACIPlayerController::OnPrevWeapon);
	CIInput->BindAction(PauseAction, ETriggerEvent::Started, this, &ACIPlayerController::OnPausePressed);
	CIInput->BindAction(SlotActions[0], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot1);
	CIInput->BindAction(SlotActions[1], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot2);
	CIInput->BindAction(SlotActions[2], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot3);
	CIInput->BindAction(SlotActions[3], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot4);
	CIInput->BindAction(SlotActions[4], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot5);
	PushInputComponent(CIInput);
}

void ACIPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	if (!InPawn)
	{
		return;
	}

	if (!InPawn->FindComponentByClass<UCIWeaponComponent>())
	{
		UCIWeaponComponent* Weapons = NewObject<UCIWeaponComponent>(InPawn, TEXT("CI_Weapons"));
		Weapons->RegisterComponent();
		InPawn->AddInstanceComponent(Weapons);
	}

	UCIHealthComponent* Health = InPawn->FindComponentByClass<UCIHealthComponent>();
	if (!Health)
	{
		Health = NewObject<UCIHealthComponent>(InPawn, TEXT("CI_Health"));
		Health->RegisterComponent();
		InPawn->AddInstanceComponent(Health);
	}
	Health->OnDeath.RemoveAll(this);
	Health->OnDeath.AddUObject(this, &ACIPlayerController::OnPlayerDied);

	bDead = false;
	ApplyUserSettings();
}

UCIWeaponComponent* ACIPlayerController::GetWeapons() const
{
	const APawn* MyPawn = GetPawn();
	return MyPawn ? MyPawn->FindComponentByClass<UCIWeaponComponent>() : nullptr;
}

void ACIPlayerController::AttachEnemyAudio(AActor* Actor)
{
	if (!Actor || Actor == GetPawn() || Actor->FindComponentByClass<UCIEnemyAudioComponent>())
	{
		return;
	}
	if (!Actor->GetClass()->GetName().Contains(TEXT("Enemy")))
	{
		return;
	}
	UCIEnemyAudioComponent* Audio = NewObject<UCIEnemyAudioComponent>(Actor);
	Audio->RegisterComponent();
	Actor->AddInstanceComponent(Audio);
}

void ACIPlayerController::OnActorSpawned(AActor* Actor)
{
	AttachEnemyAudio(Actor);
}

void ACIPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	const UCIGameSettings* Settings = UCIGameSettings::Get();
	const float Now = GetWorld()->GetTimeSeconds();
	bool bCombat = false;
	if (const APawn* MyPawn = GetPawn())
	{
		const UCIWeaponComponent* Weapons = MyPawn->FindComponentByClass<UCIWeaponComponent>();
		const UCIHealthComponent* Health = MyPawn->FindComponentByClass<UCIHealthComponent>();
		bCombat = (Weapons && Now - Weapons->GetLastCombatTime() < 6.0f) || (Health && Now - Health->GetLastDamageTime() < 6.0f);
	}
	CombatMix = FMath::FInterpTo(CombatMix, bCombat ? 1.0f : 0.0f, DeltaTime, 1.2f);

	const float MusicVolume = Settings->MusicMultiplier();
	if (AmbientMusic)
	{
		AmbientMusic->SetVolumeMultiplier(FMath::Max(0.001f, (1.0f - 0.8f * CombatMix) * MusicVolume));
	}
	if (CombatMusic)
	{
		CombatMusic->SetVolumeMultiplier(FMath::Max(0.001f, CombatMix * MusicVolume));
	}
}

void ACIPlayerController::UpdateRotation(float DeltaTime)
{
	RotationInput *= UCIGameSettings::Get()->MouseSensitivity;
	Super::UpdateRotation(DeltaTime);
}

void ACIPlayerController::ApplyUserSettings()
{
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	if (APawn* MyPawn = GetPawn())
	{
		if (UCameraComponent* Camera = MyPawn->FindComponentByClass<UCameraComponent>())
		{
			Camera->SetFieldOfView(Settings->FieldOfView);
		}
	}
}

// ------------------------------------------------------------------ input handlers

void ACIPlayerController::OnFireStarted()
{
	if (bDead || IsPaused())
	{
		return;
	}
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StartFire();
	}
}

void ACIPlayerController::OnFireStopped()
{
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StopFire();
	}
}

void ACIPlayerController::OnNextWeapon()
{
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->CycleWeapon(1);
	}
}

void ACIPlayerController::OnPrevWeapon()
{
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->CycleWeapon(-1);
	}
}

void ACIPlayerController::SelectSlot(int32 Index)
{
	if (bDead || IsPaused())
	{
		return;
	}
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->SelectWeapon(Index);
	}
}

void ACIPlayerController::OnSlot1() { SelectSlot(0); }
void ACIPlayerController::OnSlot2() { SelectSlot(1); }
void ACIPlayerController::OnSlot3() { SelectSlot(2); }
void ACIPlayerController::OnSlot4() { SelectSlot(3); }
void ACIPlayerController::OnSlot5() { SelectSlot(4); }

void ACIPlayerController::OnPausePressed()
{
	TogglePauseMenu();
}

// ------------------------------------------------------------------ pause menu

void ACIPlayerController::TogglePauseMenu()
{
	if (bDead)
	{
		return;
	}
	if (PauseWidget && PauseWidget->IsInViewport())
	{
		ResumeGame();
		return;
	}

	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StopFire();
	}
	if (!PauseWidget)
	{
		PauseWidget = CreateWidget<UCIPauseMenuWidget>(this, UCIPauseMenuWidget::StaticClass());
	}
	if (!PauseWidget)
	{
		return;
	}
	SetPause(true);
	PauseWidget->AddToViewport(50);

	FInputModeGameAndUI Mode;
	Mode.SetWidgetToFocus(PauseWidget->TakeWidget());
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	Mode.SetHideCursorDuringCapture(false);
	SetInputMode(Mode);
	SetShowMouseCursor(true);
}

void ACIPlayerController::ResumeGame()
{
	if (PauseWidget)
	{
		PauseWidget->CloseSettings();
		PauseWidget->RemoveFromParent();
	}
	SetPause(false);
	SetInputMode(FInputModeGameOnly());
	SetShowMouseCursor(false);
	ApplyUserSettings();
}

void ACIPlayerController::GoToMainMenu()
{
	SetPause(false);
	UGameplayStatics::OpenLevel(this, FName(*MainMenuMap));
}

void ACIPlayerController::QuitToDesktop()
{
	UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
}

void ACIPlayerController::ShowMessage(const FText& Message)
{
	if (HUDWidget)
	{
		HUDWidget->ShowMessage(Message);
	}
}

// ------------------------------------------------------------------ death

void ACIPlayerController::OnPlayerDied()
{
	bDead = true;
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StopFire();
	}
	if (APawn* MyPawn = GetPawn())
	{
		MyPawn->DisableInput(this);
	}
	if (HUDWidget)
	{
		HUDWidget->ShowDeath();
	}
	GetWorldTimerManager().SetTimer(RestartTimer, this, &ACIPlayerController::RestartAfterDeath, 3.0f, false);
}

void ACIPlayerController::RestartAfterDeath()
{
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)));
}
