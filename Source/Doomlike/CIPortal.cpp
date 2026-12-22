#include "CIPortal.h"
#include "CIRun.h"
#include "CIArenaDirector.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CISpriteActor.h"
#include "Components/AudioComponent.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/Texture2D.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "CIWeaponComponent.h"
#include "TimerManager.h"
#include "EngineUtils.h"

FString ACIPortal::CheckpointLevel;
FName ACIPortal::CheckpointPortal;
TArray<bool> ACIPortal::SavedOwned;
TArray<int32> ACIPortal::SavedAmmo;
bool ACIPortal::bDeathRestart = false;

void ACIPortal::ClearCheckpoint()
{
	CheckpointLevel.Reset();
	CheckpointPortal = NAME_None;
	SavedOwned.Reset();
	SavedAmmo.Reset();
}

ACIPortal::ACIPortal()
{
	PrimaryActorTick.bCanEverTick = true;

	Trigger = CreateDefaultSubobject<USphereComponent>(TEXT("Trigger"));
	Trigger->InitSphereRadius(130.0f);
	Trigger->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Trigger->SetGenerateOverlapEvents(true);
	SetRootComponent(Trigger);

	Sprite = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(Trigger);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->CastShadow = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Trigger);
	Light->SetLightColor(FLinearColor(0.5f, 0.4f, 1.0f));
	Light->SetIntensity(0.0f);
	Light->SetAttenuationRadius(1400.0f);
	Light->SetCastShadows(false);
}

void ACIPortal::BeginPlay()
{
	Super::BeginPlay();
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_Portal_"), 8)) { Frames.Add(Tex); }
	if (UMaterialInterface* Base = CIAssets::SpriteMaterial())
	{
		SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
		FMaterialSpriteElement Element;
		Element.Material = SpriteMID;
		Element.bSizeIsInScreenSpace = false;
		Element.BaseSizeX = Size;
		Element.BaseSizeY = Size;
		Sprite->SetElements({ Element });
		if (Frames.Num() > 0)
		{
			SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[0]);
		}
	}
	Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, Size * 0.5f - 40.0f));
	Trigger->OnComponentBeginOverlap.AddDynamic(this, &ACIPortal::OnOverlap);
	SetShown(false);
	if (bStartActive)
	{
		Activate();
	}
	if (!bDeathRestart)
	{
		ClearCheckpoint();  // a fresh start (Play in editor, new game) begins at the first arena
	}
	else if (!CheckpointLevel.IsEmpty() && CheckpointPortal == GetFName()
		&& CheckpointLevel == UGameplayStatics::GetCurrentLevelName(this, true))
	{
		// The player died after using this portal: put them back on the other side once their pawn exists.
		FTimerHandle Handle;
		GetWorldTimerManager().SetTimer(Handle, this, &ACIPortal::RespawnAtCheckpoint, 0.2f, false);
	}
}

void ACIPortal::RespawnAtCheckpoint()
{
	bDeathRestart = false;
	APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Pawn)
	{
		FTimerHandle Handle;
		GetWorldTimerManager().SetTimer(Handle, this, &ACIPortal::RespawnAtCheckpoint, 0.2f, false);
		return;
	}
	if (UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>())
	{
		for (int32 i = 0; i < SavedOwned.Num(); ++i)
		{
			if (SavedOwned[i] && !Weapons->IsOwned(i))
			{
				Weapons->GiveWeapon(i, 0);
			}
		}
		for (int32 t = 1; t < SavedAmmo.Num(); ++t)
		{
			const int32 Missing = SavedAmmo[t] - Weapons->GetAmmo(static_cast<ECIAmmoType>(t));
			if (Missing > 0)
			{
				Weapons->GiveAmmo(static_cast<ECIAmmoType>(t), Missing);
			}
		}
	}
	for (TActorIterator<ACIArenaDirector> It(GetWorld()); It; ++It)
	{
		if (It->PortalToOpen == this)
		{
			It->StopArena();
		}
	}
	TeleportPlayer(Pawn, true);
}

void ACIPortal::SetShown(bool bShown)
{
	Sprite->SetVisibility(bShown);
	Light->SetIntensity(bShown ? 9000.0f : 0.0f);
}

void ACIPortal::Activate()
{
	if (bActive)
	{
		return;
	}
	bActive = true;
	bUsed = false;
	SetShown(true);
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Portal_Open")), 0.9f);
	if (USoundBase* LoopSound = CIAssets::Sound(TEXT("S_Portal_Loop")))
	{
		Loop = UGameplayStatics::SpawnSoundAttached(LoopSound, Trigger, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset,
			true, UCIGameSettings::Get()->SfxMultiplier(), 1.0f, 0.0f, FCIAudio::Attenuation());
	}
	if (!OpenMessage.IsEmpty())
	{
		if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetWorld()->GetFirstPlayerController()))
		{
			PC->ShowMessage(OpenMessage);
		}
	}
	// Re-check in case the player is already standing inside.
	TArray<AActor*> Inside;
	Trigger->GetOverlappingActors(Inside, APawn::StaticClass());
	for (AActor* A : Inside)
	{
		OnOverlap(Trigger, A, nullptr, 0, false, FHitResult());
	}
}

void ACIPortal::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bActive)
	{
		return;
	}
	Elapsed += DeltaSeconds;
	if (SpriteMID && Frames.Num() > 0)
	{
		SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[FMath::FloorToInt(Elapsed / 0.07f) % Frames.Num()]);
	}
	Light->SetIntensity(9000.0f + FMath::Sin(Elapsed * 4.0f) * 3000.0f);
}

void ACIPortal::TeleportPlayer(APawn* Pawn, bool bFromCheckpoint)
{
	if (ACIPlayerController* TeleportPC = Pawn ? Cast<ACIPlayerController>(Pawn->GetController()) : nullptr)
	{
		TeleportPC->ForgetSafeSpot();
	}
	if (!Destination || !Pawn)
	{
		return;
	}
	if (!bFromCheckpoint)
	{
		FCIRun::Checkpoint.bValid = false;   // this portal is the newer place to come back to
		CheckpointLevel = UGameplayStatics::GetCurrentLevelName(this, true);
		CheckpointPortal = GetFName();
		SavedOwned.Reset();
		SavedAmmo.Reset();
		if (const UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>())
		{
			for (int32 i = 0; i < UCIWeaponComponent::NumWeapons; ++i) { SavedOwned.Add(Weapons->IsOwned(i)); }
			for (int32 t = 0; t <= static_cast<int32>(ECIAmmoType::Belt); ++t) { SavedAmmo.Add(Weapons->GetAmmo(static_cast<ECIAmmoType>(t))); }
		}
	}
	const FVector Arrive = Destination->GetActorLocation();
	const FRotator Facing(0.0f, Destination->GetActorRotation().Yaw, 0.0f);
	Pawn->TeleportTo(Arrive, Facing, false, true);
	if (AController* C = Pawn->GetController())
	{
		C->SetControlRotation(Facing);
	}
	TArray<UTexture2D*> Burst;
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6)) { Burst.Add(Tex); }
	ACISpriteActor::SpawnFX(GetWorld(), Arrive + Facing.Vector() * 150.0f, Burst, 0.06f, 260.0f, FLinearColor(0.5f, 0.4f, 1.0f), 15000.0f);

	if (ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController()))
	{
		if (!ArrivalMessage.IsEmpty())
		{
			PC->ShowMessage(ArrivalMessage);
		}
	}
	if (DirectorToStart)
	{
		DirectorToStart->StartArena();
	}
}

void ACIPortal::OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	APawn* Pawn = Cast<APawn>(OtherActor);
	if (!bActive || bUsed || !Pawn || !Pawn->IsPlayerControlled())
	{
		return;
	}
	bUsed = true;
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Teleport")), 1.0f);

	ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController());
	if (PC && EndsChapter())
	{
		// Chapter review first; the portal does its job when the player continues.
		TWeakObjectPtr<ACIPortal> Self(this);
		TWeakObjectPtr<APawn> Who(Pawn);
		PC->CompleteChapter(bVictoryPortal || !LevelToOpen.IsEmpty(), [Self, Who]()
		{
			if (Self.IsValid() && Who.IsValid())
			{
				Self->FinishUse(Who.Get());
			}
		});
		return;
	}
	FinishUse(Pawn);
}

bool ACIPortal::EndsChapter() const
{
	return bVictoryPortal || !LevelToOpen.IsEmpty() || ActorHasTag(TEXT("CIChapter2")) || ActorHasTag(TEXT("CIChapter3"));
}

void ACIPortal::FinishUse(APawn* Pawn)
{
	if (bVictoryPortal)
	{
		if (ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController()))
		{
			PC->ShowEndScreen(true);
		}
		return;
	}
	if (!LevelToOpen.IsEmpty())
	{
		FCIRun::TravelTo(this, LevelToOpen, Pawn);
		return;
	}
	if (!Destination)
	{
		bUsed = false;
		return;
	}
	TeleportPlayer(Pawn, false);
	// The portal closes behind the player.
	bActive = false;
	SetShown(false);
	if (Loop)
	{
		Loop->Stop();
	}
}
