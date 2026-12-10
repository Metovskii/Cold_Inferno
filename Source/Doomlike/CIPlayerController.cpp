#include "CIPlayerController.h"
#include "CIEnemy.h"
#include "CIPortal.h"
#include "CIInteractable.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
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
	InteractAction = MakeAction(TEXT("CI_Interact"));

	InputContext->MapKey(FireAction, EKeys::LeftMouseButton);
	InputContext->MapKey(NextAction, EKeys::MouseScrollUp);
	InputContext->MapKey(PrevAction, EKeys::MouseScrollDown);
	InputContext->MapKey(PauseAction, EKeys::Escape);
	InputContext->MapKey(PauseAction, EKeys::P);
	InputContext->MapKey(InteractAction, EKeys::E);
	InputContext->MapKey(InteractAction, EKeys::F);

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
	CIInput->BindAction(InteractAction, ETriggerEvent::Started, this, &ACIPlayerController::OnInteract);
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

	// Free look: the camera follows the full control rotation, so the player can look up and down.
	if (UCameraComponent* Camera = InPawn->FindComponentByClass<UCameraComponent>())
	{
		Camera->bUsePawnControlRotation = true;
	}
	if (PlayerCameraManager)
	{
		PlayerCameraManager->ViewPitchMin = -85.0f;
		PlayerCameraManager->ViewPitchMax = 85.0f;
	}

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
	// ACIEnemy has its own voice; only the project's original enemy Blueprints get this component.
	if (!Actor || Actor == GetPawn() || Actor->IsA<ACIEnemy>() || Actor->FindComponentByClass<UCIEnemyAudioComponent>())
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
	if (GetWorld()->GetTimeSeconds() >= NextFocusCheck)
	{
		NextFocusCheck = GetWorld()->GetTimeSeconds() + 0.1f;
		UpdateFocus();
	}

}

void ACIPlayerController::UpdateFocus()
{
	ACIInteractable* Found = nullptr;
	if (GetPawn() && PlayerCameraManager && !bDead)
	{
		const FVector Start = PlayerCameraManager->GetCameraLocation();
		const FVector End = Start + PlayerCameraManager->GetCameraRotation().Vector() * 280.0f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(CIInteract), false, GetPawn());
		if (GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(20.0f), Params))
		{
			ACIInteractable* Candidate = Cast<ACIInteractable>(Hit.GetActor());
			Found = Candidate && Candidate->CanInteract() ? Candidate : nullptr;
		}
		if (!Found)
		{
			// Forgiving fallback: anything usable close by and roughly in front of the player.
			const FVector Forward = PlayerCameraManager->GetCameraRotation().Vector().GetSafeNormal2D();
			float Best = 260.0f;
			for (TActorIterator<ACIInteractable> It(GetWorld()); It; ++It)
			{
				const FVector To = It->GetActorLocation() - GetPawn()->GetActorLocation();
				const float Dist = To.Size();
				if (It->CanInteract() && Dist < Best && FVector::DotProduct(To.GetSafeNormal2D(), Forward) > 0.6f)
				{
					Best = Dist;
					Found = *It;
				}
			}
		}
	}
	if (Found != Focused.Get() && HUDWidget)
	{
		HUDWidget->SetPrompt(Found ? FText::FromString(FString::Printf(TEXT("[E]  %s"), *Found->Prompt.ToString())) : FText::GetEmpty());
	}
	Focused = Found;
}

void ACIPlayerController::OnInteract()
{
	if (bDead || IsPaused())
	{
		return;
	}
	UpdateFocus();
	if (ACIInteractable* Target = Focused.Get())
	{
		Target->Interact(GetPawn());
		Focused = nullptr;
		if (HUDWidget)
		{
			HUDWidget->SetPrompt(FText::GetEmpty());
		}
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
	ACIPortal::MarkDeathRestart();
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)));
}
