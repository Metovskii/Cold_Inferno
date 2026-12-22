#include "CIAbilityComponent.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIBoss.h"
#include "CIEnemy.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CIProjectile.h"
#include "CIRun.h"
#include "CISpriteActor.h"
#include "Camera/PlayerCameraManager.h"
#include "EngineUtils.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"

double UCIAbilityComponent::ReadyAt[3] = { 0.0, 0.0, 0.0 };

UCIAbilityComponent::UCIAbilityComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UCIAbilityComponent::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; i < 3; ++i)
	{
		bWasReady[i] = GetRemaining(i) <= 0.0f;
	}
}

FText UCIAbilityComponent::AbilityName(int32 Index)
{
	switch (Index)
	{
	case 0: return CILoc::T(TEXT("BUZ NOVASI"));
	case 1: return CILoc::T(TEXT("\u00C7I\u011E H\u00DCCUMU"));
	case 2: return CILoc::T(TEXT("BUZ METEORU"));
	default: return FText::GetEmpty();
	}
}

FString UCIAbilityComponent::AbilityKey(int32 Index)
{
	return Index >= 0 && Index < 3 ? UCIGameSettings::KeyName(UCIGameSettings::Get()->GetKey(7 + Index)) : FString();
}

const TCHAR* UCIAbilityComponent::AbilityIcon(int32 Index)
{
	static const TCHAR* Icons[] = { TEXT("T_Ability_Nova"), TEXT("T_Ability_Dash"), TEXT("T_Ability_Meteor") };
	return Index >= 0 && Index < 3 ? Icons[Index] : TEXT("");
}

float UCIAbilityComponent::GetRemaining(int32 Index) const
{
	if (Index < 0 || Index >= 3)
	{
		return 0.0f;
	}
	return FMath::Max(0.0f, float(ReadyAt[Index] - FPlatformTime::Seconds()));
}

bool UCIAbilityComponent::IsInvulnerable() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() < InvulnerableUntil;
}

void UCIAbilityComponent::Say(const FText& Text) const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (ACIPlayerController* PC = Pawn ? Cast<ACIPlayerController>(Pawn->GetController()) : nullptr)
	{
		PC->ShowMessage(Text);
	}
}

bool UCIAbilityComponent::TryUse(int32 Index)
{
	if (!FCIRun::HasAbility(Index))
	{
		return false;  // not earned yet: the key does nothing
	}
	const float Remaining = GetRemaining(Index);
	if (Remaining > 0.0f)
	{
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Door_Locked")), 0.5f, 1.4f);
		Say(FText::FromString(CILoc::Printf(TEXT("%s haz\u0131r de\u011Fil  \u00B7  %d sn"), *AbilityName(Index).ToString(), FMath::CeilToInt(Remaining))));
		return false;
	}
	ReadyAt[Index] = FPlatformTime::Seconds() + Cooldown * FCIRun::CooldownScale();
	bWasReady[Index] = false;
	FCIRun::OnAbilityUsed();
	switch (Index)
	{
	case 0: Nova(); break;
	case 1: Dash(); break;
	case 2: Meteor(); break;
	default: break;
	}
	return true;
}

void UCIAbilityComponent::Nova()
{
	APawn* Pawn = Cast<APawn>(GetOwner());
	if (!Pawn)
	{
		return;
	}
	const FVector Center = Pawn->GetActorLocation();
	AController* By = Pawn->GetController();
	TArray<ACIEnemy*> Targets;
	for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && FVector::Dist(It->GetActorLocation(), Center) <= NovaRadius)
		{
			Targets.Add(*It);
		}
	}
	for (ACIEnemy* Enemy : Targets)
	{
		Enemy->Freeze(4.0f);
		const float Falloff = 1.0f - 0.5f * FMath::Clamp(FVector::Dist(Enemy->GetActorLocation(), Center) / NovaRadius, 0.0f, 1.0f);
		UGameplayStatics::ApplyDamage(Enemy, NovaDamage * Falloff, By, Pawn, UCIAbilityDamageType::StaticClass());
	}
	// Enemy fireballs in the blast turn to snow.
	for (TActorIterator<ACIProjectile> It(GetWorld()); It; ++It)
	{
		if (Cast<ACIEnemy>(It->GetInstigator()) && FVector::Dist(It->GetActorLocation(), Center) <= NovaRadius)
		{
			It->Destroy();
		}
	}
	const TArray<UTexture2D*> Burst = CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6);
	ACISpriteActor::SpawnFX(GetWorld(), Center, Burst, 0.06f, 520.0f, FLinearColor(0.5f, 0.95f, 1.0f), 60000.0f);
	for (int32 Ring = 1; Ring <= 2; ++Ring)
	{
		const int32 Count = 8 * Ring;
		for (int32 i = 0; i < Count; ++i)
		{
			const float A = 2.0f * PI * i / Count;
			ACISpriteActor::SpawnFX(GetWorld(), Center + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * NovaRadius * 0.42f * Ring,
				Burst, 0.05f + 0.02f * Ring, 260.0f, FLinearColor::Black, 0.0f);
		}
	}
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Ability_Nova")), 1.0f, 1.0f);
	ACIPlayerController::ShakeAt(this, Center, 1.1f, 1000.0f);
	Say(FText::FromString(TEXT("BUZ NOVASI!")));
}

void UCIAbilityComponent::Dash()
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!Character)
	{
		return;
	}
	const AController* C = Character->GetController();
	DashDir = (C ? C->GetControlRotation().Vector() : Character->GetActorForwardVector()).GetSafeNormal2D();
	if (DashDir.IsNearlyZero())
	{
		DashDir = Character->GetActorForwardVector();
	}
	const float Now = GetWorld()->GetTimeSeconds();
	DashUntil = Now + 0.42f;
	InvulnerableUntil = Now + 0.7f;
	DashHit.Reset();
	Character->LaunchCharacter(DashDir * 2600.0f + FVector(0.0f, 0.0f, 180.0f), true, true);
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Ability_Dash")), 1.0f, 1.0f);
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(Character->GetController()))
	{
		PC->AddShake(0.6f);
	}
}

void UCIAbilityComponent::Meteor()
{
	APawn* Pawn = Cast<APawn>(GetOwner());
	APlayerController* PC = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (!PC || !PC->PlayerCameraManager)
	{
		return;
	}
	const FVector Start = PC->PlayerCameraManager->GetCameraLocation();
	const FVector End = Start + PC->PlayerCameraManager->GetCameraRotation().Vector() * 9000.0f;
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIMeteor), false, Pawn);
	FVector Target = End;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		Target = Hit.ImpactPoint;
	}
	// Land on the floor under the aim point (aiming at a wall or an enemy still hits the ground there).
	FHitResult Floor;
	if (GetWorld()->LineTraceSingleByChannel(Floor, Target + FVector(0, 0, 50), Target - FVector(0, 0, 4000), ECC_WorldStatic, Params))
	{
		Target = Floor.ImpactPoint;
	}
	FMeteor M;
	M.To = Target;
	M.From = Target + FVector(-600.0f, 300.0f, 2600.0f);
	M.Start = GetWorld()->GetTimeSeconds();
	M.Duration = 0.75f;
	TArray<UTexture2D*> Rock = CIAssets::Frames(TEXT("FX"), TEXT("T_Meteor_"), 4);
	if (Rock.Num() == 0)
	{
		Rock = CIAssets::Frames(TEXT("FX"), TEXT("T_IceSpear_"), 4);
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (ACISpriteActor* Visual = GetWorld()->SpawnActor<ACISpriteActor>(ACISpriteActor::StaticClass(), M.From, FRotator::ZeroRotator, SpawnParams))
	{
		Visual->Frames.Reset();
		for (UTexture2D* T : Rock) { Visual->Frames.Add(T); }
		Visual->WorldSize = 340.0f;
		Visual->FrameTime = 0.06f;
		Visual->bStandOnGround = false;
		Visual->LightColor = FLinearColor(0.5f, 0.9f, 1.0f);
		Visual->LightIntensity = 40000.0f;
		Visual->Refresh();
		M.Visual = Visual;
	}
	// Telegraph on the ground so the player (and the player only) sees where it lands.
	ACISpriteActor::SpawnFX(GetWorld(), Target + FVector(0, 0, 30), CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6), 0.12f, MeteorRadius,
		FLinearColor(0.4f, 0.9f, 1.0f), 20000.0f);
	Meteors.Add(M);
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Ability_Meteor")), 1.0f, 1.0f);
}

void UCIAbilityComponent::MeteorImpact(const FVector& At)
{
	APawn* Pawn = Cast<APawn>(GetOwner());
	TArray<AActor*> Ignore;
	Ignore.Add(Pawn);
	UGameplayStatics::ApplyRadialDamageWithFalloff(this, MeteorDamage, MeteorDamage * 0.25f, At + FVector(0, 0, 60), MeteorRadius * 0.35f, MeteorRadius, 1.0f,
		UCIAbilityDamageType::StaticClass(), Ignore, Pawn, Pawn ? Pawn->GetController() : nullptr, ECC_Visibility);
	for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && FVector::Dist(It->GetActorLocation(), At) < MeteorRadius * 0.8f)
		{
			It->Freeze(2.0f);
		}
	}
	const TArray<UTexture2D*> Ice = CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6);
	ACISpriteActor::SpawnFX(GetWorld(), At + FVector(0, 0, 120), Ice, 0.07f, MeteorRadius * 1.3f, FLinearColor(0.5f, 0.95f, 1.0f), 90000.0f);
	for (int32 i = 0; i < 6; ++i)
	{
		const float A = 2.0f * PI * i / 6.0f;
		ACISpriteActor::SpawnFX(GetWorld(), At + FVector(FMath::Cos(A), FMath::Sin(A), 0.3f) * MeteorRadius * 0.55f, Ice, 0.06f, 300.0f);
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Meteor_Impact")), At, 1.0f, 1.0f);
	ACIPlayerController::ShakeAt(this, At, 1.6f, MeteorRadius * 4.0f);
}

void UCIAbilityComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const float Now = GetWorld()->GetTimeSeconds();

	for (int32 i = 0; i < 3; ++i)
	{
		const bool bReady = GetRemaining(i) <= 0.0f;
		if (bReady && !bWasReady[i] && FCIRun::HasAbility(i))
		{
			FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Ability_Ready")), 0.8f, 1.0f + 0.1f * i);
			Say(FText::FromString(CILoc::Printf(TEXT("%s HAZIR  [%s]"), *AbilityName(i).ToString(), *AbilityKey(i))));
		}
		bWasReady[i] = bReady;
	}

	if (Now < DashUntil)
	{
		ACharacter* Character = Cast<ACharacter>(GetOwner());
		if (Character)
		{
			// Keep the speed up through the dash, then let normal movement take over.
			UCharacterMovementComponent* Move = Character->GetCharacterMovement();
			const FVector Vel = Move->Velocity;
			Move->Velocity = FVector(DashDir.X * 2600.0f, DashDir.Y * 2600.0f, FMath::Max(Vel.Z, -200.0f));
			const FVector At = Character->GetActorLocation();
			for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
			{
				ACIEnemy* Enemy = *It;
				if (Enemy->IsDead() || DashHit.Contains(Enemy) || FVector::Dist(Enemy->GetActorLocation(), At) > 300.0f)
				{
					continue;
				}
				DashHit.Add(Enemy);
				UGameplayStatics::ApplyDamage(Enemy, DashDamage, Character->GetController(), Character, UCIAbilityDamageType::StaticClass());
				if (!Enemy->IsDead() && !Cast<ACIBoss>(Enemy))
				{
					const FVector Side = (Enemy->GetActorLocation() - At).GetSafeNormal2D();
					Enemy->LaunchCharacter((DashDir + Side) * 700.0f + FVector(0, 0, 450.0f), true, true);
				}
				FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Ice_Shatter")), Enemy->GetActorLocation(), 0.8f, 1.2f);
				ACIPlayerController::ConfirmHit(this, Enemy->IsDead());
			}
			if (Now >= NextTrail)
			{
				NextTrail = Now + 0.05f;
				ACISpriteActor::SpawnFX(GetWorld(), At - DashDir * 80.0f, CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), 0.04f, 160.0f);
			}
		}
	}

	for (int32 i = Meteors.Num() - 1; i >= 0; --i)
	{
		FMeteor& M = Meteors[i];
		const float T = FMath::Clamp((Now - M.Start) / M.Duration, 0.0f, 1.0f);
		if (ACISpriteActor* Visual = M.Visual.Get())
		{
			Visual->SetActorLocation(FMath::Lerp(M.From, M.To, T * T));
		}
		if (T >= 1.0f)
		{
			if (ACISpriteActor* Visual = M.Visual.Get())
			{
				Visual->Destroy();
			}
			MeteorImpact(M.To);
			Meteors.RemoveAt(i);
		}
	}
}
