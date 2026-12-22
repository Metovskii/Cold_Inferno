#include "CIPlayerController.h"
#include "Misc/PackageName.h"
#include "NavigationSystem.h"
#include "NavMesh/RecastNavMesh.h"
#include "Components/PointLightComponent.h"
#include "CILoc.h"
#include "CIAbilityComponent.h"
#include "CIRun.h"
#include "CIEnemy.h"
#include "CIPortal.h"
#include "CIArenaDirector.h"
#include "CIInteractable.h"
#include "CIScores.h"
#include "CIEnemy.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "CIAssets.h"
#include "CIEnemyAudioComponent.h"
#include "CIGameSettings.h"
#include "CIHealthComponent.h"
#include "CIWeaponComponent.h"
#include "UI/CIHUDWidget.h"
#include "UI/CIEndScreenWidget.h"
#include "UI/CIChapterReviewWidget.h"
#include "CIProgress.h"
#include "GameFramework/Character.h"
#include "GameFramework/InputSettings.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/PlatformTime.h"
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
#include "CIBoss.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"

ACIPlayerController::ACIPlayerController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

int32 ACIPlayerController::RunKills = 0;
int32 ACIPlayerController::RunDeaths = 0;
double ACIPlayerController::RunStartTime = 0.0;
bool ACIPlayerController::bDeathReload = false;
TSet<FName> ACIPlayerController::FoundSecrets;

void ACIPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (IsLocalPlayerController())
	{
		const FString Level = FCIRun::LevelName(this);
		if (!FCIRun::bTransition && !bDeathReload && Level == FPackageName::GetShortName(FString(FCIRun::ShowcaseMap())))
		{
			FCIRun::PrepareShowcase();   // Play in editor or a map given on the command line
		}
		const bool bArrived = FCIRun::bTransition;
		if ((!bDeathReload && !bArrived) || FCIRun::bChapterStart)
		{
			// A fresh run: main menu "new game" or chapter select, play again, or Play in editor.
			RunKills = 0;
			RunDeaths = 0;
			RunStartTime = FPlatformTime::Seconds();
			FoundSecrets.Reset();
			if (!bArrived)
			{
				FCIRun::Reset();
				if (!FCIRun::bChapterStart)
				{
					// Play in editor / new game without a slot: the level's own chapter.
					FCIRun::BeginChapter(FMath::Max(1, FCIRun::LevelChapter(this)));
				}
			}
		}
		FCIRun::bChapterStart = false;
		LimitLightDistance();
		CountChapterSecrets();
		if (!FCIRun::VisitedLevels.Contains(Level))
		{
			FCIRun::VisitedLevels.Add(Level);
			for (TActorIterator<ACISecretArea> It(GetWorld()); It; ++It)
			{
				++FCIRun::SecretsTotal;
			}
		}
		SecretsTotal = FCIRun::SecretsTotal;
		if (bArrived)
		{
			FCIRun::LevelEntry = FCIRun::Pending;
			FCIRun::LevelEntry.Level = Level;
		}
		const bool bRestore = bArrived || (bDeathReload && FCIRun::LevelEntry.bValid && FCIRun::LevelEntry.Level == Level);
		const FCIRun::FCheckpoint& Point = FCIRun::Checkpoint;
		const bool bRestoreCheckpoint = bDeathReload && Point.bValid && Point.Level == Level && Point.Chapter == FCIRun::Stats.Chapter;
		if (!bDeathReload)
		{
			FCIRun::Checkpoint.bValid = false;
		}
		FCIRun::bTransition = false;
		bDeathReload = false;
		if (bRestore)
		{
			// The pawn gets its weapon and health components on possess; give them the carried state right after.
			FTimerHandle Handle;
			GetWorldTimerManager().SetTimer(Handle, this, &ACIPlayerController::ApplyCarriedState, 0.15f, false);
		}
		if (bRestoreCheckpoint)
		{
			// After the portals (0.2 s) have put the player back on their side of the map.
			FTimerHandle Handle;
			GetWorldTimerManager().SetTimer(Handle, this, &ACIPlayerController::RestoreCheckpoint, 0.45f, false);
		}
	}
	if (!IsLocalPlayerController())
	{
		return;
	}

	BuildNavigation();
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
	JumpAction = MakeAction(TEXT("CI_Jump"));

	AbilityActions.Reset();
	for (int32 i = 0; i < 3; ++i)
	{
		AbilityActions.Add(MakeAction(*FString::Printf(TEXT("CI_Ability%d"), i + 1)));
	}
	SlotActions.Reset();
	for (int32 i = 0; i < 5; ++i)
	{
		SlotActions.Add(MakeAction(*FString::Printf(TEXT("CI_Slot%d"), i + 1)));
	}
	MapKeys();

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
	CIInput->BindAction(JumpAction, ETriggerEvent::Started, this, &ACIPlayerController::OnJumpStarted);
	CIInput->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACIPlayerController::OnJumpStopped);
	CIInput->BindAction(SlotActions[0], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot1);
	CIInput->BindAction(SlotActions[1], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot2);
	CIInput->BindAction(SlotActions[2], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot3);
	CIInput->BindAction(SlotActions[3], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot4);
	CIInput->BindAction(SlotActions[4], ETriggerEvent::Started, this, &ACIPlayerController::OnSlot5);
	CIInput->BindAction(AbilityActions[0], ETriggerEvent::Started, this, &ACIPlayerController::OnAbility1);
	CIInput->BindAction(AbilityActions[1], ETriggerEvent::Started, this, &ACIPlayerController::OnAbility2);
	CIInput->BindAction(AbilityActions[2], ETriggerEvent::Started, this, &ACIPlayerController::OnAbility3);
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

	if (!InPawn->FindComponentByClass<UCIAbilityComponent>())
	{
		UCIAbilityComponent* Abilities = NewObject<UCIAbilityComponent>(InPawn, TEXT("CI_Abilities"));
		Abilities->RegisterComponent();
		InPawn->AddInstanceComponent(Abilities);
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

		// v0.11 look, on top of every map's own volume: open shadows (dark halls stay dark but readable), a soft glow
		// around fire and ice, a lighter vignette and a touch more colour.
		FPostProcessSettings& Look = Camera->PostProcessSettings;
		Look.bOverride_ColorGammaShadows = true;
		Look.ColorGammaShadows = FVector4(1.0f, 1.0f, 1.0f, 1.18f);
		Look.bOverride_ColorGainMidtones = true;
		Look.ColorGainMidtones = FVector4(1.0f, 1.0f, 1.0f, 1.08f);
		Look.bOverride_ColorContrast = true;
		Look.ColorContrast = FVector4(1.0f, 1.0f, 1.0f, 1.06f);
		Look.bOverride_BloomIntensity = true;
		Look.BloomIntensity = 0.7f;
		Look.bOverride_VignetteIntensity = true;
		Look.VignetteIntensity = 0.3f;
		Look.bOverride_MotionBlurAmount = true;
		Look.MotionBlurAmount = 0.0f;
	}
	if (PlayerCameraManager)
	{
		PlayerCameraManager->ViewPitchMin = -85.0f;
		PlayerCameraManager->ViewPitchMax = 85.0f;
	}

	if (ACharacter* PlayerChar = Cast<ACharacter>(InPawn))
	{
		UCharacterMovementComponent* Move = PlayerChar->GetCharacterMovement();
		Move->JumpZVelocity = FMath::Max(Move->JumpZVelocity, 560.0f);
		Move->AirControl = FMath::Max(Move->AirControl, 0.45f);
		// v0.10.2 classic feel: the player outruns every fireball sideways and starts / stops almost at once
		Move->MaxWalkSpeed = 950.0f;
		Move->MaxAcceleration = 9000.0f;
		Move->BrakingDecelerationWalking = 7000.0f;
		Move->GroundFriction = 12.0f;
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

void ACIPlayerController::TickActor(float DeltaTime, ELevelTick TickType, FActorTickFunction& ThisTickFunction)
{
	Super::TickActor(DeltaTime, TickType, ThisTickFunction);
	// PlayerTick does not run while the game is paused; these do.
	if (IsLocalPlayerController() && HasActorBegunPlay())
	{
		UpdateMusic(FMath::Min(float(FApp::GetDeltaTime()), 0.1f));
		if (IsTour())
		{
			TickTour();
		}
		else if (!SelfTest().IsEmpty())
		{
			TickSelfTest();
		}
	}
}

void ACIPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (IsDemoMode() && IsLocalPlayerController())
	{
		TickDemo(DeltaTime);
	}
	else if (!IsTour() && SelfTest().IsEmpty() && !FApp::HasFocus() && !FApp::IsBenchmarking() && !IsPaused() && !bDead && GetPawn() && !FParse::Param(FCommandLine::Get(), TEXT("CINoFocusPause")))
	{
		TogglePauseMenu();   // the player switched to another window: do not let the horde win meanwhile
	}
	UpdateHints();

	// Camera shake: a decaying random wobble added on top of the view (aim is not affected).
	if (APawn* MyPawn = GetPawn())
	{
		if (UCameraComponent* Camera = MyPawn->FindComponentByClass<UCameraComponent>())
		{
			Camera->ClearAdditiveOffset();
			if (ShakeAmount > 0.01f)
			{
				ShakeTime += DeltaTime;
				const float A = ShakeAmount * UCIGameSettings::Get()->ShakeScale;
				const FRotator Wobble(FMath::Sin(ShakeTime * 61.0f) * 1.6f * A, FMath::Sin(ShakeTime * 47.0f + 1.3f) * 1.2f * A, FMath::Sin(ShakeTime * 53.0f + 2.1f) * 0.8f * A);
				const FVector Offset(0.0f, FMath::Sin(ShakeTime * 71.0f) * 2.0f * A, FMath::Sin(ShakeTime * 67.0f + 0.7f) * 2.5f * A);
				Camera->AddAdditiveOffset(FTransform(Wobble, Offset), 0.0f);
				ShakeAmount = FMath::FInterpTo(ShakeAmount, 0.0f, DeltaTime, 6.0f);
			}
		}
	}
	if (HUDWidget)
	{
		HUDWidget->SetKeys(bRedKey, bBlueKey);
	}
	if (GetWorld()->GetTimeSeconds() >= NextFocusCheck)
	{
		NextFocusCheck = GetWorld()->GetTimeSeconds() + 0.1f;
		UpdateFocus();
	}
	GuardAgainstFalling();
}

void ACIPlayerController::GuardAgainstFalling()
{
	ACharacter* Walker = Cast<ACharacter>(GetPawn());
	if (!Walker || !Walker->GetCharacterMovement())
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (Walker->GetCharacterMovement()->IsMovingOnGround())
	{
		if (Now >= NextSafeSpotTime)
		{
			// Remember where the player last stood firmly (a little after landing, not on the very edge).
			NextSafeSpotTime = Now + 0.5f;
			LastSafeSpot = Walker->GetActorLocation();
			bHasSafeSpot = true;
		}
		return;
	}
	// Fell off the world: back to the last safe spot, with a small penalty.
	if (bHasSafeSpot && Walker->GetActorLocation().Z < LastSafeSpot.Z - 2500.0f)
	{
		Walker->GetCharacterMovement()->StopMovementImmediately();
		Walker->SetActorLocation(LastSafeSpot + FVector(0.0f, 0.0f, 20.0f), false, nullptr, ETeleportType::ResetPhysics);
		UGameplayStatics::ApplyDamage(Walker, 10.0f, this, nullptr, UDamageType::StaticClass());
		ShowMessage(FText::FromString(TEXT("Dikkat: u\u00E7urum!")));
	}
}

bool ACIPlayerController::GiveKey(ECIKey Key)
{
	bool& Slot = Key == ECIKey::Red ? bRedKey : bBlueKey;
	if (Key == ECIKey::None || Slot)
	{
		return false;
	}
	Slot = true;
	return true;
}

FName ACIPlayerController::SecretKey(const UObject* WorldContext, FName Id)
{
	return FName(*FString::Printf(TEXT("%s.%s"), *FCIRun::LevelName(WorldContext), *Id.ToString()));
}

bool ACIPlayerController::IsSecretFound(const UObject* WorldContext, FName Id)
{
	return FoundSecrets.Contains(SecretKey(WorldContext, Id));
}

void ACIPlayerController::ApplyCarriedState()
{
	APawn* MyPawn = GetPawn();
	if (!MyPawn || !MyPawn->FindComponentByClass<UCIWeaponComponent>())
	{
		FTimerHandle Handle;
		GetWorldTimerManager().SetTimer(Handle, this, &ACIPlayerController::ApplyCarriedState, 0.15f, false);
		return;
	}
	FCIRun::LevelEntry.Apply(MyPawn);

	// Chapter select into the castle hall or the inner tower: go through that chapter's portal in MAP_Arena.
	const int32 Jump = FCIRun::JumpChapter;
	FCIRun::JumpChapter = 0;
	if (Jump > 1)
	{
		const FName Tag(*FString::Printf(TEXT("CIChapter%d"), Jump));
		for (TActorIterator<ACIPortal> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(Tag))
			{
				for (TActorIterator<ACIArenaDirector> D(GetWorld()); D; ++D)
				{
					if (D->bAutoStart)
					{
						D->StopArena();
					}
				}
				It->SendPlayer(MyPawn);
				break;
			}
		}
	}
}

void ACIPlayerController::NotifyKill(bool bByAbility, bool bBoss)
{
	++RunKills;
	FCIRun::OnKill(bByAbility, bBoss);
}

void ACIPlayerController::CheckLiveAchievements(const UObject* WorldContext)
{
	UCISaveSlot* Slot = UCISaveSlot::Active();
	const int32 New = CIProgress::CheckLiveAchievements(Slot);
	if (!New)
	{
		return;
	}
	UCISaveSlot::SaveActive();
	ACIPlayerController* PC = WorldContext ? Cast<ACIPlayerController>(UGameplayStatics::GetPlayerController(WorldContext, 0)) : nullptr;
	if (!PC)
	{
		return;
	}
	for (int32 i = 0; i < UCISaveSlot::NumAchievements; ++i)
	{
		if (New & (1 << i))
		{
			PC->GrantAchievementReward(i, true);
		}
	}
}

void ACIPlayerController::GrantAchievementReward(int32 Index, bool bAnnounce)
{
	APawn* MyPawn = GetPawn();
	if (UCIHealthComponent* Health = MyPawn ? MyPawn->FindComponentByClass<UCIHealthComponent>() : nullptr)
	{
		Health->Heal(25.0f, 200.0f);
		Health->AddArmor(25.0f, 200.0f);
	}
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		for (const ECIAmmoType T : { ECIAmmoType::Bullets, ECIAmmoType::Shells, ECIAmmoType::Cells, ECIAmmoType::Belt })
		{
			const bool bUsable = T == ECIAmmoType::Bullets
				|| (T == ECIAmmoType::Shells && Weapons->IsOwned(UCIWeaponComponent::WShotgun))
				|| (T == ECIAmmoType::Belt && Weapons->IsOwned(UCIWeaponComponent::WMachineGun))
				|| (T == ECIAmmoType::Cells && (Weapons->IsOwned(UCIWeaponComponent::WPlasma) || Weapons->IsOwned(UCIWeaponComponent::WCryo)));
			if (bUsable)
			{
				Weapons->GiveAmmo(T, FMath::Max(1, Weapons->GetMaxAmmo(T) / 4));
			}
		}
	}
	if (bAnnounce)
	{
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Rune_Activate")), 1.0f, 1.1f);
		ShowMessage(FText::FromString(CILoc::Tr(TEXT("BA\u015EARIM A\u00C7ILDI")) + TEXT(":  ") + CIProgress::AchievementName(Index).ToString()
			+ TEXT("   \u00B7   ") + CILoc::Tr(TEXT("\u00D6d\u00FCl: +25 can, +25 z\u0131rh, cephane"))));
	}
}

void ACIPlayerController::CountChapterSecrets()
{
	if (FCIRun::Stats.SecretsTotal >= 0)
	{
		return;
	}
	int32 Count = 0;
	for (TActorIterator<ACISecretArea> It(GetWorld()); It; ++It)
	{
		Count += It->Chapter() == FCIRun::Stats.Chapter ? 1 : 0;
	}
	FCIRun::Stats.SecretsTotal = Count;
	FCIRun::Stats.StartTime = FPlatformTime::Seconds();  // the clock starts once the level is there
}

void ACIPlayerController::FoundSecret(FName InId, int32 Chapter)
{
	const FName Id = SecretKey(this, InId);
	if (FoundSecrets.Contains(Id))
	{
		return;
	}
	FoundSecrets.Add(Id);
	FCIRun::OnSecret(Chapter > 0 ? Chapter : FCIRun::Stats.Chapter);
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Secret_Found")), 1.0f, 1.0f);
	ShowMessage(FText::FromString(CILoc::Printf(TEXT("G\u0130ZL\u0130 ALAN BULUNDU!  %d / %d"), FoundSecrets.Num(), FMath::Max(SecretsTotal, FoundSecrets.Num()))));
	CheckLiveAchievements(this);
}

void ACIPlayerController::AddShake(float Amount)
{
	ShakeAmount = FMath::Clamp(ShakeAmount + Amount, 0.0f, 1.8f);
}

void ACIPlayerController::ShakeAt(const UObject* WorldContext, const FVector& Location, float Strength, float Radius)
{
	ACIPlayerController* PC = WorldContext ? Cast<ACIPlayerController>(UGameplayStatics::GetPlayerController(WorldContext, 0)) : nullptr;
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || Radius <= 0.0f)
	{
		return;
	}
	const float D = FVector::Dist(Pawn->GetActorLocation(), Location);
	if (D < Radius)
	{
		PC->AddShake(Strength * (1.0f - D / Radius));
	}
}

void ACIPlayerController::NotifyHeadshot(const UObject* WorldContext)
{
	ACIPlayerController* PC = WorldContext ? Cast<ACIPlayerController>(UGameplayStatics::GetPlayerController(WorldContext, 0)) : nullptr;
	if (!PC)
	{
		return;
	}
	if (PC->HUDWidget)
	{
		PC->HUDWidget->ShowHeadshot();
	}
	FCIAudio::Play2D(PC, CIAssets::Sound(TEXT("S_Hit_Confirm")), 0.6f, 1.45f);
	if (UCISaveSlot* Slot = UCISaveSlot::Active())
	{
		++Slot->Headshots;
		CheckLiveAchievements(PC);
	}
}

void ACIPlayerController::ConfirmHit(const UObject* WorldContext, bool bKill)
{
	ACIPlayerController* PC = WorldContext ? Cast<ACIPlayerController>(UGameplayStatics::GetPlayerController(WorldContext, 0)) : nullptr;
	if (!PC)
	{
		return;
	}
	if (PC->HUDWidget)
	{
		PC->HUDWidget->ShowHitMarker(bKill);
	}
	FCIAudio::Play2D(PC, CIAssets::Sound(bKill ? TEXT("S_Kill_Confirm") : TEXT("S_Hit_Confirm")), bKill ? 0.8f : 0.45f, FMath::FRandRange(0.97f, 1.03f));
}

void ACIPlayerController::OnPlayerDamaged(const FVector& FromLocation, float Amount)
{
	AddShake(FMath::Clamp(Amount / 30.0f, 0.15f, 1.0f));
	const APawn* MyPawn = GetPawn();
	if (!HUDWidget || !MyPawn || FromLocation.IsNearlyZero())
	{
		return;
	}
	// Angle of the attacker relative to where the player looks: 0 = ahead, 90 = right.
	const FVector To = (FromLocation - MyPawn->GetActorLocation()).GetSafeNormal2D();
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X)) - GetControlRotation().Yaw;
	HUDWidget->ShowDamageDirection(FRotator::NormalizeAxis(Yaw));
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
		HUDWidget->SetPrompt(Found ? FText::FromString(FString::Printf(TEXT("[%s]  %s"), *UCIGameSettings::KeyName(UCIGameSettings::Get()->GetKey(6)), *CILoc::Tr(Found->Prompt.ToString()))) : FText::GetEmpty());
	}
	Focused = Found;
}

void ACIPlayerController::OnJumpStarted()
{
	if (ACharacter* PlayerChar = Cast<ACharacter>(GetPawn()))
	{
		if (!bDead && !IsPaused())
		{
			PlayerChar->Jump();
		}
	}
}

void ACIPlayerController::OnJumpStopped()
{
	if (ACharacter* PlayerChar = Cast<ACharacter>(GetPawn()))
	{
		PlayerChar->StopJumping();
	}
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
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	RotationInput *= Settings->MouseSensitivity;
	// The stick is read here and not through an axis mapping: degrees per second, whatever the frame rate, with a
	// curve that keeps small movements precise.
	if (!bDead && !IsPaused())
	{
		auto Curve = [](float V) { return FMath::Abs(V) < 0.12f ? 0.0f : FMath::Sign(V) * FMath::Pow((FMath::Abs(V) - 0.12f) / 0.88f, 1.7f); };
		const float Turn = 230.0f * Settings->GamepadSensitivity * DeltaTime;
		RotationInput.Yaw += Curve(GetInputAnalogKeyState(EKeys::Gamepad_RightX)) * Turn;
		RotationInput.Pitch += Curve(GetInputAnalogKeyState(EKeys::Gamepad_RightY)) * Turn * 0.7f * (Settings->bInvertY ? -1.0f : 1.0f);
	}
	Super::UpdateRotation(DeltaTime);
}

void ACIPlayerController::MapKeys()
{
	if (!InputContext)
	{
		return;
	}
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	InputContext->UnmapAll();
	InputContext->MapKey(FireAction, Settings->GetKey(5));
	InputContext->MapKey(InteractAction, Settings->GetKey(6));
	InputContext->MapKey(JumpAction, Settings->GetKey(4));
	InputContext->MapKey(NextAction, Settings->GetKey(10));
	InputContext->MapKey(PrevAction, Settings->GetKey(11));
	InputContext->MapKey(PauseAction, EKeys::Escape);
	InputContext->MapKey(PauseAction, EKeys::P);
	// Gamepad
	InputContext->MapKey(FireAction, EKeys::Gamepad_RightTrigger);
	InputContext->MapKey(NextAction, EKeys::Gamepad_RightShoulder);
	InputContext->MapKey(PrevAction, EKeys::Gamepad_LeftShoulder);
	InputContext->MapKey(PauseAction, EKeys::Gamepad_Special_Right);
	InputContext->MapKey(InteractAction, EKeys::Gamepad_FaceButton_Left);
	InputContext->MapKey(JumpAction, EKeys::Gamepad_FaceButton_Bottom);
	const FKey AbilityPads[] = { EKeys::Gamepad_FaceButton_Top, EKeys::Gamepad_LeftTrigger, EKeys::Gamepad_FaceButton_Right };
	for (int32 i = 0; i < AbilityActions.Num(); ++i)
	{
		InputContext->MapKey(AbilityActions[i], Settings->GetKey(7 + i));
		InputContext->MapKey(AbilityActions[i], AbilityPads[i]);
	}
	const FKey SlotKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five };
	for (int32 i = 0; i < SlotActions.Num(); ++i)
	{
		InputContext->MapKey(SlotActions[i], SlotKeys[i]);
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = GetLocalPlayer() ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()) : nullptr)
	{
		FModifyContextOptions Options;
		Options.bForceImmediately = true;
		Subsystem->RequestRebuildControlMappings(Options);
	}

	// Walking and looking come from the project's legacy axis mappings: rebind those too, and add the gamepad sticks.
	if (UInputSettings* Input = UInputSettings::GetInputSettings())
	{
		struct FAxisKey { FKey Key; float Scale; };
		auto Rebind = [Input](FName Axis, const TArray<FAxisKey>& Keys)
		{
			TArray<FInputAxisKeyMapping> Old;
			Input->GetAxisMappingByName(Axis, Old);
			for (const FInputAxisKeyMapping& M : Old)
			{
				Input->RemoveAxisMapping(M, false);
			}
			for (const FAxisKey& K : Keys)
			{
				Input->AddAxisMapping(FInputAxisKeyMapping(Axis, K.Key, K.Scale), false);
			}
		};
		Rebind(TEXT("VerticalMovement"), TArray<FAxisKey>{ { Settings->GetKey(0), 1.0f }, { Settings->GetKey(1), -1.0f }, { EKeys::Gamepad_LeftY, 1.0f } });
		Rebind(TEXT("HorizontalMovement"), TArray<FAxisKey>{ { Settings->GetKey(2), -1.0f }, { Settings->GetKey(3), 1.0f }, { EKeys::Gamepad_LeftX, 1.0f } });
		Rebind(TEXT("MouseLookHorizontal"), TArray<FAxisKey>{ { EKeys::MouseX, 1.0f } });
		Rebind(TEXT("MouseLookVertical"), TArray<FAxisKey>{ { EKeys::MouseY, Settings->bInvertY ? 1.0f : -1.0f } });
		Input->ForceRebuildKeymaps();
		if (PlayerInput)
		{
			PlayerInput->ForceRebuildingKeyMaps(true);
		}
	}
}

void ACIPlayerController::ApplyUserSettings()
{
	MapKeys();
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
void ACIPlayerController::OnAbility1() { UseAbility(0); }
void ACIPlayerController::OnAbility2() { UseAbility(1); }
void ACIPlayerController::OnAbility3() { UseAbility(2); }

void ACIPlayerController::CIAllAbilities()
{
	for (int32 i = 0; i < FCIRun::NumAbilities; ++i)
	{
		FCIRun::UnlockAbility(i);
	}
	ShowMessage(FText::FromString(TEXT("T\u00FCm yetenekler a\u00E7\u0131ld\u0131 (test)")));
}

void ACIPlayerController::CIArm(int32 Weapon)
{
	if (UCIWeaponComponent* Weapons = GetPawn() ? GetPawn()->FindComponentByClass<UCIWeaponComponent>() : nullptr)
	{
		for (int32 i = 0; i < UCIWeaponComponent::NumWeapons; ++i)
		{
			Weapons->GiveWeapon(i, 999);
		}
		for (int32 i = 0; i < Weapons->Ammo.Num(); ++i)
		{
			Weapons->Ammo[i] = Weapons->MaxAmmo.IsValidIndex(i) ? Weapons->MaxAmmo[i] : 999;
		}
		Weapons->SelectWeapon(FMath::Clamp(Weapon, 0, UCIWeaponComponent::NumWeapons - 1));
	}
}

void ACIPlayerController::CIFire(int32 bOn)
{
	if (UCIWeaponComponent* Weapons = GetPawn() ? GetPawn()->FindComponentByClass<UCIWeaponComponent>() : nullptr)
	{
		if (bOn != 0)
		{
			Weapons->StartFire();
		}
		else
		{
			Weapons->StopFire();
		}
	}
}

void ACIPlayerController::CISpawn(const FString& Name, float Dist, float Angle)
{
	const APawn* Walker = GetPawn();
	const FString Path = FString::Printf(TEXT("/Game/ColdInferno/Enemies/BP_Enemy_%s.BP_Enemy_%s_C"), *Name, *Name);
	UClass* EnemyClass = LoadClass<AActor>(nullptr, *Path);
	if (!Walker || !EnemyClass)
	{
		return;
	}
	const float Yaw = GetControlRotation().Yaw + Angle;
	const FVector Dir = FRotator(0.0f, Yaw, 0.0f).Vector();
	const FVector Location = Walker->GetActorLocation() + Dir * Dist + FVector(0.0f, 0.0f, 60.0f);
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	GetWorld()->SpawnActor<AActor>(EnemyClass, Location, FRotator(0.0f, Yaw + 180.0f, 0.0f), Params);
}

void ACIPlayerController::UseAbility(int32 Index)
{
	if (bDead || IsPaused())
	{
		return;
	}
	if (UCIAbilityComponent* Abilities = GetPawn() ? GetPawn()->FindComponentByClass<UCIAbilityComponent>() : nullptr)
	{
		Abilities->TryUse(Index);
	}
}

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
	UCISaveSlot::SaveActive();
	SetPause(false);
	UGameplayStatics::OpenLevel(this, FName(*MainMenuMap));
}

void ACIPlayerController::QuitToDesktop()
{
	UCISaveSlot::SaveActive();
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

void ACIPlayerController::ShowSign(const FString& Text)
{
	if (!HUDWidget || Text.IsEmpty() || IsDemoMode() || !UCIGameSettings::Get()->bHints)
	{
		return;
	}
	FString Line = CILoc::Tr(Text);
	for (int32 i = 0; i < 10; ++i)
	{
		Line.ReplaceInline(*FString::Printf(TEXT("<%d>"), i), *UCIGameSettings::KeyName(UCIGameSettings::Get()->GetKey(i)));
	}
	HUDWidget->ShowHint(FText::FromString(Line));
}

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
	GetWorldTimerManager().SetTimer(RestartTimer, FTimerDelegate::CreateUObject(this, &ACIPlayerController::ShowEndScreen, false), 1.6f, false);
}

void ACIPlayerController::RestartAfterDeath()
{
	SetPause(false);
	if (FCIRun::bEndless)
	{
		FCIRun::StartEndless(this);
		return;
	}
	++RunDeaths;
	FCIRun::OnPlayerDeath();
	bDeathReload = true;
	ACIPortal::MarkDeathRestart();
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this, true)));
}

void ACIPlayerController::RestartFromBeginning()
{
	SetPause(false);
	ACIPortal::ClearCheckpoint();
	if (FCIRun::bShowcase || FCIRun::IsDemoBuild())
	{
		FCIRun::StartShowcase(this);
		return;
	}
	FCIRun::Reset();
	UGameplayStatics::OpenLevel(this, FName(FCIRun::FirstMap()));
}

void ACIPlayerController::CompleteChapter(bool bLeavesLevel, TFunction<void()> Then)
{
	if (ReviewWidget && ReviewWidget->IsInViewport())
	{
		return;
	}
	if (PauseWidget && PauseWidget->IsInViewport())
	{
		PauseWidget->RemoveFromParent();
	}
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StopFire();
	}
	FCIChapterStats Done = FCIRun::Stats;
	Done.FrozenSeconds = Done.Seconds();
	const int32 Chapter = Done.Chapter;
	int32 StarMask = 0;
	for (int32 i = 0; i < 3; ++i)
	{
		StarMask |= Done.Passed(CIProgress::Mission(Chapter, i)) ? (1 << i) : 0;
	}

	UCISaveSlot* Slot = UCISaveSlot::Active();
	int32 PrevStars = 0;
	float PrevBest = 0.0f;
	bool bNewRecord = false;
	int32 NewAchievements = 0;
	if (Slot)
	{
		FCIChapterRecord& R = Slot->Record(Chapter);
		PrevStars = R.Stars;
		PrevBest = R.BestSeconds;
		bNewRecord = R.Clears > 0 && Done.FrozenSeconds < R.BestSeconds;
		if (R.Clears == 0 || Done.FrozenSeconds < R.BestSeconds)
		{
			R.BestSeconds = Done.FrozenSeconds;
		}
		++R.Clears;
		R.Stars |= StarMask;
		R.BestSecrets = FMath::Max(R.BestSecrets, Done.SecretsFound);
		R.SecretsTotal = FMath::Max(R.SecretsTotal, Done.SecretsTotal);
		R.BestKills = FMath::Max(R.BestKills, Done.Kills);
		R.FewestDeaths = R.FewestDeaths < 0 ? Done.Deaths : FMath::Min(R.FewestDeaths, Done.Deaths);
		++Slot->ChaptersCleared;
		const int32 Next = FMath::Min(Chapter + 1, int32(UCISaveSlot::NumChapters));
		Slot->Unlocked = FMath::Max(Slot->Unlocked, Next);
		Slot->Chapter = Next;
		Slot->bFinished = Slot->bFinished || Chapter >= UCISaveSlot::NumChapters;
		// v0.10.2: achievements first, so their reward is in the kit the next chapter starts with
		const UCIWeaponComponent* Arsenal = GetWeapons();
		bool bAllWeapons = Arsenal != nullptr;
		for (int32 W = 0; Arsenal && W <= UCIWeaponComponent::WCryo; ++W)
		{
			bAllWeapons &= Arsenal->IsOwned(W);
		}
		NewAchievements = CIProgress::CheckAchievements(Slot, Done, bAllWeapons);
		for (int32 i = 0; i < UCISaveSlot::NumAchievements; ++i)
		{
			if (NewAchievements & (1 << i))
			{
				GrantAchievementReward(i, false);
			}
		}
		FCIPlayerSnapshot Kit;
		Kit.Capture(GetPawn());
		Slot->bHasKit = Kit.bValid && Chapter < UCISaveSlot::NumChapters;
		Slot->KitOwned = Kit.Owned;
		Slot->KitAmmo = Kit.Ammo;
		Slot->KitWeapon = Kit.Weapon;
		Slot->KitHealth = Kit.Health;
		Slot->KitArmor = Kit.Armor;
		Slot->KitAbilities = int32(FCIRun::Abilities);
		UCISaveSlot::SaveActive();
	}

	ReviewWidget = CreateWidget<UCIChapterReviewWidget>(this, UCIChapterReviewWidget::StaticClass());
	AfterReview = MoveTemp(Then);
	bReviewLeavesLevel = bLeavesLevel;
	if (!ReviewWidget)
	{
		ContinueAfterReview();
		return;
	}
	ReviewWidget->Stats = Done;
	ReviewWidget->StarMask = StarMask;
	ReviewWidget->PrevStars = PrevStars;
	ReviewWidget->PrevBest = PrevBest;
	ReviewWidget->bNewRecord = bNewRecord;
	ReviewWidget->NewAchievements = NewAchievements;
	ReviewWidget->SaveSlot = Slot;
	ReviewWidget->AddToViewport(85);
	FCIAudio::PlayMusic(this, CIAssets::Sound(TEXT("S_Music_Review")), 2.5f);
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Rune_Activate")), 1.0f, 0.8f);
	SetPause(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(ReviewWidget->TakeWidget());
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
	SetShowMouseCursor(true);
}

void ACIPlayerController::ContinueAfterReview()
{
	FCIAudio::StopMusic(1.2f);
	if (ReviewWidget)
	{
		ReviewWidget->RemoveFromParent();
		ReviewWidget = nullptr;
	}
	SetPause(false);
	SetInputMode(FInputModeGameOnly());
	SetShowMouseCursor(false);
	const int32 Chapter = FCIRun::Stats.Chapter;
	if (Chapter > 0 && Chapter < UCISaveSlot::NumChapters)
	{
		FCIRun::BeginChapter(Chapter + 1);
	}
	TFunction<void()> Then = MoveTemp(AfterReview);
	AfterReview = nullptr;
	if (Then)
	{
		Then();
	}
	if (!bReviewLeavesLevel)
	{
		CountChapterSecrets();  // the next chapter is in this level (castle hall, inner tower)
	}
}

void ACIPlayerController::CIDropScore(int32 Rank)
{
	UCIScores::Remove(Rank);
}

void ACIPlayerController::ShowEndScreen(bool bVictory)
{
	if (EndScreen && EndScreen->IsInViewport())
	{
		return;
	}
	if (PauseWidget && PauseWidget->IsInViewport())
	{
		PauseWidget->RemoveFromParent();
	}
	if (UCIWeaponComponent* Weapons = GetWeapons())
	{
		Weapons->StopFire();
	}
	EndScreen = CreateWidget<UCIEndScreenWidget>(this, UCIEndScreenWidget::StaticClass());
	if (!EndScreen)
	{
		RestartAfterDeath();
		return;
	}
	EndScreen->bVictory = bVictory;
	EndScreen->Kills = RunKills;
	EndScreen->Deaths = RunDeaths;
	EndScreen->Seconds = float(FPlatformTime::Seconds() - RunStartTime);
	EndScreen->Secrets = FoundSecrets.Num();
	EndScreen->SecretsTotal = SecretsTotal;
	EndScreen->Difficulty = UCIGameSettings::Get()->Difficulty;
	if (FCIRun::bEndless)
	{
		EndScreen->EndlessWave = FMath::Max(1, FCIRun::EndlessWave);
		EndScreen->bEndlessRecord = !IsTour() && UCIGameSettings::Get()->SubmitEndless(EndScreen->EndlessWave, RunKills);
		EndScreen->bCheckpoint = false;
	}
	else
	{
		EndScreen->bCheckpoint = FCIRun::Checkpoint.bValid && FCIRun::Checkpoint.Chapter == FCIRun::Stats.Chapter;
	}
	if (bVictory)
	{
		// Stars: all secrets, no deaths, under 20 minutes.
		EndScreen->bStarSecrets = SecretsTotal > 0 && FoundSecrets.Num() >= SecretsTotal;
		EndScreen->bStarNoDeath = RunDeaths == 0;
		EndScreen->bStarTime = EndScreen->Seconds < 20.0f * 60.0f;
		FCIScoreEntry Entry;
		Entry.Seconds = EndScreen->Seconds;
		Entry.Kills = RunKills;
		Entry.Deaths = RunDeaths;
		Entry.Secrets = FoundSecrets.Num();
		Entry.SecretsTotal = SecretsTotal;
		Entry.Stars = int32(EndScreen->bStarSecrets) + int32(EndScreen->bStarNoDeath) + int32(EndScreen->bStarTime);
		Entry.Difficulty = EndScreen->Difficulty;
		EndScreen->bShowcase = FCIRun::bShowcase;
		EndScreen->Rank = FCIRun::FirstChapter <= 1 && !FCIRun::bShowcase ? UCIScores::Submit(Entry) : 0;
	}
	EndScreen->AddToViewport(80);
	if (bVictory)
	{
		bDead = true;  // no more pause menu / firing
		FCIAudio::Play2D(this, CIAssets::Sound(EndScreen->Rank == 1 ? TEXT("S_New_Record") : TEXT("S_Rune_Activate")), 1.0f, 0.9f);
	}
	SetPause(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(EndScreen->TakeWidget());
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
	SetShowMouseCursor(true);
}

bool ACIPlayerController::TakeCheckpoint(ACIArenaDirector* Cleared)
{
	APawn* MyPawn = GetPawn();
	if (FCIRun::bEndless || bDead || !MyPawn || !Cleared)
	{
		return false;
	}
	FCIRun::FCheckpoint& Point = FCIRun::Checkpoint;
	const FString Level = FCIRun::LevelName(this);
	if (!Point.bValid || Point.Level != Level || Point.Chapter != FCIRun::Stats.Chapter)
	{
		Point = FCIRun::FCheckpoint();
	}
	Point.Level = Level;
	Point.Chapter = FCIRun::Stats.Chapter;
	Point.Cleared.Add(Cleared->GetFName());
	Point.Kit.Capture(MyPawn);
	Point.Kit.Health = FMath::Max(Point.Kit.Health, 60.0f);   // no way back into a fight that is already lost
	Point.Where = bHasSafeSpot ? LastSafeSpot : MyPawn->GetActorLocation();
	Point.Yaw = GetControlRotation().Yaw;
	Point.bRedKey = bRedKey;
	Point.bBlueKey = bBlueKey;
	Point.bValid = Point.Kit.bValid;
	return Point.bValid;
}

void ACIPlayerController::RestoreCheckpoint()
{
	APawn* MyPawn = GetPawn();
	if (!MyPawn || !MyPawn->FindComponentByClass<UCIWeaponComponent>())
	{
		FTimerHandle Handle;
		GetWorldTimerManager().SetTimer(Handle, this, &ACIPlayerController::RestoreCheckpoint, 0.15f, false);
		return;
	}
	const FCIRun::FCheckpoint& Point = FCIRun::Checkpoint;
	for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
	{
		if (Point.Cleared.Contains(It->GetFName()))
		{
			It->RestoreCleared();
		}
	}
	Point.Kit.Apply(MyPawn);
	bRedKey = Point.bRedKey;
	bBlueKey = Point.bBlueKey;
	bHasSafeSpot = false;
	MyPawn->TeleportTo(Point.Where + FVector(0.0f, 0.0f, 10.0f), FRotator(0.0f, Point.Yaw, 0.0f), false, true);
	SetControlRotation(FRotator(0.0f, Point.Yaw, 0.0f));
	ShowMessage(FText::FromString(TEXT("Kontrol noktas\u0131ndan devam")));
}

void ACIPlayerController::UpdateMusic(float DeltaTime)
{
	if (!IsLocalPlayerController() || IsDemoMode())
	{
		return;
	}
	if (Stems.Num() == 0)
	{
		// All three start together and keep running in step; only their volumes change.
		for (const TCHAR* Name : { TEXT("S_Music_Explore"), TEXT("S_Music_Combat"), TEXT("S_Music_Boss") })
		{
			UAudioComponent* Stem = nullptr;
			if (USoundBase* Sound = CIAssets::Sound(Name))
			{
				Sound->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
				Stem = UGameplayStatics::CreateSound2D(this, Sound, 1.0f, 1.0f, 0.0f, nullptr, false, false);
			}
			if (Stem)
			{
				Stem->bIsUISound = true;   // goes on, softer, behind the pause menu
				Stem->SetVolumeMultiplier(0.0f);
				Stem->Play();
			}
			Stems.Add(Stem);
		}
	}
	NextMoodCheck -= DeltaTime;
	if (NextMoodCheck <= 0.0f)
	{
		NextMoodCheck = 0.4f;
		int32 Mood = 0;
		if (ACIBoss::GetActive())
		{
			Mood = 2;
		}
		else
		{
			for (TActorIterator<ACIArenaDirector> It(GetWorld()); It && Mood == 0; ++It)
			{
				Mood = It->IsFighting() ? 1 : 0;
			}
			const APawn* MyPawn = GetPawn();
			for (TActorIterator<ACIEnemy> It(GetWorld()); It && Mood == 0 && MyPawn; ++It)
			{
				Mood = !It->IsDead() && It->IsAwake() && FVector::Dist(It->GetActorLocation(), MyPawn->GetActorLocation()) < 3500.0f ? 1 : 0;
			}
		}
		MusicMood = (ReviewWidget && ReviewWidget->IsInViewport()) ? -1 : bDead ? 0 : Mood;
	}
	static const float Level[3] = { 1.1f, 0.62f, 0.62f };
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	const float Master = Settings->MasterVolume * Settings->MusicVolume * (IsPaused() ? 0.45f : 1.0f);
	for (int32 i = 0; i < Stems.Num(); ++i)
	{
		// Into a fight quickly, out of it slowly.
		const float Want = i == MusicMood ? Level[i] : 0.0f;
		StemVolume[i] = FMath::FInterpConstantTo(StemVolume[i], Want, DeltaTime, Want > StemVolume[i] ? (i == 0 ? 0.35f : 1.1f) : 0.4f);
		if (Stems[i])
		{
			Stems[i]->SetVolumeMultiplier(StemVolume[i] * Master);
		}
	}
}

void ACIPlayerController::RegenerateShowcaseAmmo()
{
	// The demo chapter is about using everything, not about counting shells: ammunition slowly refills by itself.
	const float Now = GetWorld()->GetTimeSeconds();
	UCIWeaponComponent* Weapons = GetWeapons();
	if (!FCIRun::bShowcase || !Weapons || bDead || Now < NextAmmoRegen)
	{
		return;
	}
	NextAmmoRegen = Now + 1.0f;
	for (const ECIAmmoType Type : { ECIAmmoType::Bullets, ECIAmmoType::Shells, ECIAmmoType::Cells, ECIAmmoType::Belt })
	{
		Weapons->GiveAmmo(Type, FMath::Max(1, Weapons->GetMaxAmmo(Type) / 40));
	}
}

void ACIPlayerController::UpdateHints()
{
	UCIGameSettings* Settings = UCIGameSettings::Get();
	const APawn* MyPawn = GetPawn();
	RegenerateShowcaseAmmo();
	if (FCIRun::bShowcase || !Settings->bHints || !HUDWidget || !MyPawn || bDead || IsPaused() || IsDemoMode() || GetWorld()->GetTimeSeconds() < NextHintTime)
	{
		return;
	}
	NextHintTime = GetWorld()->GetTimeSeconds() + 0.5f;
	auto Key = [Settings](int32 Index) { return UCIGameSettings::KeyName(Settings->GetKey(Index)); };
	const UCIWeaponComponent* Weapons = GetWeapons();
	int32 Owned = 0;
	for (int32 i = 0; Weapons && i < UCIWeaponComponent::NumWeapons; ++i)
	{
		Owned += Weapons->IsOwned(i) ? 1 : 0;
	}
	const UCIHealthComponent* Health = MyPawn->FindComponentByClass<UCIHealthComponent>();
	struct FHint { bool bWhen; FString Text; };
	const FHint Hints[] = {
		{ true, FString::Printf(TEXT("[%s %s %s %s]  %s"), *Key(0), *Key(2), *Key(1), *Key(3), *CILoc::Tr(TEXT("Hareket et. Durma: ko\u015Fan oyuncu ate\u015F toplar\u0131ndan s\u0131yr\u0131l\u0131r."))) },
		{ true, FString::Printf(TEXT("[%s]  %s"), *Key(5), *CILoc::Tr(TEXT("Ate\u015F et. Kafadan vuru\u015F iki kat hasar verir."))) },
		{ Owned >= 2, FString::Printf(TEXT("[1-5]  %s"), *CILoc::Tr(TEXT("Silah de\u011Fi\u015Ftir. Pompal\u0131 yak\u0131nda, tabanca uzakta i\u015F g\u00F6r\u00FCr."))) },
		{ RunKills >= 6, CILoc::Tr(TEXT("Turuncu \u00E7ekirdekli kristaller patlar: d\u00FC\u015Fmanlar yanlar\u0131ndayken vur.")) },
		{ RunKills >= 14, CILoc::Tr(TEXT("\u00C7atlak duvarlar\u0131 ve parlayan r\u00FCnleri ara: her b\u00F6l\u00FCmde gizli alanlar var.")) },
		{ Health && Health->Health < 35.0f, CILoc::Tr(TEXT("Can\u0131n azald\u0131: geri \u00E7ekil, k\u0131rm\u0131z\u0131 iksir ara.")) },
		{ FCIRun::HasAbility(0), FString::Printf(TEXT("[%s]  %s"), *Key(7), *CILoc::Tr(TEXT("Buz Novas\u0131: \u00E7evrendeki herkesi dondurur. Donan d\u00FC\u015Fman daha \u00E7ok hasar al\u0131r."))) },
		{ FCIRun::HasAbility(1), FString::Printf(TEXT("[%s]  %s"), *Key(8), *CILoc::Tr(TEXT("\u00C7\u0131\u011F H\u00FCcumu: ileri at\u0131l, \u00F6n\u00FCndekileri ez."))) },
		{ FCIRun::HasAbility(2), FString::Printf(TEXT("[%s]  %s"), *Key(9), *CILoc::Tr(TEXT("Buz Meteoru: bakt\u0131\u011F\u0131n yere d\u00FC\u015Fer. Kalkanlar\u0131 yetenekler k\u0131rar."))) } };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Hints); ++i)
	{
		if (Hints[i].bWhen && !(Settings->HintsSeen & (1 << i)))
		{
			Settings->HintsSeen |= 1 << i;
			if (!IsTour())
			{
				Settings->Save();
			}
			HUDWidget->ShowHint(FText::FromString(Hints[i].Text));
			NextHintTime = GetWorld()->GetTimeSeconds() + 9.0f;
			return;
		}
	}
}

void ACIPlayerController::BuildNavigation()
{
	// The maps are saved by a commandlet, which cannot build their navigation mesh, and a running game only rebuilds the
	// tiles around things that move: without this, enemies out of sight had no way round the walls of chapters 4-10.
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Nav || !TActorIterator<ACIArenaDirector>(GetWorld()))
	{
		return;
	}
	const double Start = FPlatformTime::Seconds();
	// The gallery stairs have steps up to 40 cm high and 40 cm deep: characters climb 45, but the default mesh (35 cm
	// climb, 19 cm cells) takes such steps for ledges and cut most galleries off from the floor.
	for (ANavigationData* Data : Nav->NavDataSet)
	{
		if (ARecastNavMesh* Mesh = Cast<ARecastNavMesh>(Data))
		{
			for (uint8 i = 0; i < static_cast<uint8>(ENavigationDataResolution::MAX); ++i)
			{
				Mesh->SetAgentMaxStepHeight(static_cast<ENavigationDataResolution>(i), 45.0f);
				Mesh->SetCellSize(static_cast<ENavigationDataResolution>(i), 10.0f);
			}
		}
	}
	Nav->Build();
	UE_LOG(LogTemp, Display, TEXT("ColdInferno: navigation built in %.2f s"), FPlatformTime::Seconds() - Start);
}

void ACIPlayerController::LimitLightDistance()
{
	// Level lights placed by the map scripts have no draw distance: past ~6000 units they only cost frame time.
	int32 Changed = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UPointLightComponent*> Lights(*It);
		for (UPointLightComponent* PointLight : Lights)
		{
			if (PointLight && PointLight->MaxDrawDistance <= 0.0f)
			{
				PointLight->MaxDrawDistance = FMath::Max(5000.0f, PointLight->AttenuationRadius * 3.0f);
				PointLight->MaxDistanceFadeRange = 1000.0f;
				PointLight->MarkRenderStateDirty();
				++Changed;
			}
		}
	}
	UE_LOG(LogTemp, Log, TEXT("ColdInferno: %d lights given a draw distance"), Changed);
}
