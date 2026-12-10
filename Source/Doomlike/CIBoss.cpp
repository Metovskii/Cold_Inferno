#include "CIBoss.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CISpriteActor.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

TWeakObjectPtr<ACIBoss> ACIBoss::Active;

ACIBoss::ACIBoss()
{
	MaxHealth = 4000.0f;
	WalkSpeed = 260.0f;
	AttackType = ECIEnemyAttack::Projectile;
	AttackRange = 4000.0f;
	KeepDistance = 1100.0f;
	AttackCooldown = 1.6f;
	AttackWindup = 0.35f;
	PainChance = 0.04f;
	BodyScale = 5.0f;
	HoverHeight = 70.0f;
	SightRange = 9000.0f;
	VoicePitch = 0.5f;
	DropChance = 0.0f;
	bStartAwake = true;
}

ACIBoss* ACIBoss::GetActive()
{
	ACIBoss* Boss = Active.Get();
	return Boss && !Boss->IsDead() && Boss->IsAwake() ? Boss : nullptr;
}

void ACIBoss::BeginPlay()
{
	Super::BeginPlay();
	CastFlipbook = AttackFlipbook;
	Active = this;
	NextSummon = GetWorld()->GetTimeSeconds() + 6.0f;
}

void ACIBoss::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearAllTimersForObject(this);
	if (Active.Get() == this)
	{
		Active = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

void ACIBoss::Say(const FString& Text) const
{
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->ShowMessage(FText::FromString(Text));
	}
}

void ACIBoss::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsDead() || !IsAwake())
	{
		return;
	}
	if (!bAnnounced)
	{
		bAnnounced = true;
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Boss_Roar")), 1.0f, 1.0f);
	}
}

int32 ACIBoss::AliveMinions() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AActor>& M : Minions)
	{
		const ACIEnemy* Enemy = Cast<ACIEnemy>(M.Get());
		Count += Enemy && !Enemy->IsDead() ? 1 : 0;
	}
	return Count;
}

void ACIBoss::OnAttackChosen(APawn* Player)
{
	const float Now = GetWorld()->GetTimeSeconds();
	const float Distance = FVector::Dist2D(GetActorLocation(), Player->GetActorLocation());

	if (Now >= NextSummon && AliveMinions() < MaxMinions)
	{
		Pattern = EPattern::Summon;
		NextSummon = Now + SummonInterval * (bEnraged ? 0.65f : 1.0f);
	}
	else if (Distance < 800.0f)
	{
		Pattern = EPattern::Slam;  // punish standing close
	}
	else
	{
		static const EPattern Calm[] = { EPattern::Volley, EPattern::Ring, EPattern::Volley, EPattern::Spiral };
		static const EPattern Angry[] = { EPattern::Ring, EPattern::Spiral, EPattern::Volley, EPattern::Ring, EPattern::Slam };
		Pattern = bEnraged ? Angry[Step % UE_ARRAY_COUNT(Angry)] : Calm[Step % UE_ARRAY_COUNT(Calm)];
		if (Pattern == EPattern::Slam && Distance > 1500.0f)
		{
			Pattern = EPattern::Spiral;
		}
		++Step;
	}

	switch (Pattern)
	{
	case EPattern::Ring: AttackFlipbook = RingFlipbook ? RingFlipbook : CastFlipbook; break;
	case EPattern::Slam: AttackFlipbook = SlamFlipbook ? SlamFlipbook : CastFlipbook; break;
	case EPattern::Summon: AttackFlipbook = SummonFlipbook ? SummonFlipbook : CastFlipbook; break;
	default: AttackFlipbook = CastFlipbook; break;
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Boss_Cast")), GetActorLocation(), 1.0f, bEnraged ? 1.15f : 1.0f);
}

void ACIBoss::PerformAttack(APawn* Player)
{
	switch (Pattern)
	{
	case EPattern::Volley:
	{
		const FVector Target = PlayerAimPoint(Player);
		const FVector Muzzle = MuzzleLocation(Target);
		const FVector Aim = (Target - Muzzle).GetSafeNormal();
		const int32 Count = bEnraged ? 7 : 5;
		for (int32 i = 0; i < Count; ++i)
		{
			LaunchFireball(Muzzle, Aim.RotateAngleAxis((i - (Count - 1) * 0.5f) * 7.0f, FVector::UpVector), 1500.0f, VolleyDamage, 44.0f);
		}
		break;
	}
	case EPattern::Ring:
	{
		FireRing(Player, bEnraged ? 22 : 16, FMath::FRandRange(0.0f, 360.0f), bEnraged ? 2 : 3);
		if (bEnraged)
		{
			// A second ring half a step later, rotated so the first ring's gap is not safe forever.
			TWeakObjectPtr<APawn> Target = Player;
			GetWorldTimerManager().SetTimer(SecondRingTimer, FTimerDelegate::CreateWeakLambda(this, [this, Target]()
			{
				if (APawn* P = Target.Get())
				{
					if (!IsDead())
					{
						FireRing(P, 22, FMath::FRandRange(0.0f, 360.0f), 2);
					}
				}
			}), 0.55f, false);
		}
		break;
	}
	case EPattern::Spiral:
		SpiralTarget = Player;
		SpiralShotsLeft = bEnraged ? 40 : 28;
		SpiralAngle = FMath::FRandRange(0.0f, 360.0f);
		GetWorldTimerManager().SetTimer(SpiralTimer, this, &ACIBoss::SpiralStep, 0.07f, true);
		break;
	case EPattern::Slam:
		Slam(Player);
		break;
	case EPattern::Summon:
		Summon(bEnraged ? MinionsPerSummon + 2 : MinionsPerSummon);
		break;
	}
}

void ACIBoss::FireRing(APawn* Player, int32 Count, float AngleOffset, int32 GapSize)
{
	const FVector Target = PlayerAimPoint(Player);
	const FVector Center = GetActorLocation() + FVector(0.0f, 0.0f, HoverHeight * 0.5f);
	// Tilt the ring toward the player's height so it sweeps through where the player stands.
	const float Pitch = FMath::Atan2(Target.Z - Center.Z, FMath::Max(300.0f, FVector::Dist2D(Target, Center)));
	const int32 GapStart = FMath::RandRange(0, Count - 1);
	for (int32 i = 0; i < Count; ++i)
	{
		const int32 FromGap = (i - GapStart + Count) % Count;
		if (FromGap < GapSize)
		{
			continue;  // the gap the player can slip through
		}
		const float Yaw = FMath::DegreesToRadians(AngleOffset + 360.0f * i / Count);
		const FVector Dir = FVector(FMath::Cos(Yaw) * FMath::Cos(Pitch), FMath::Sin(Yaw) * FMath::Cos(Pitch), FMath::Sin(Pitch));
		LaunchFireball(Center + Dir * (GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 40.0f), Dir, 950.0f, RingDamage, 40.0f, 0.2f);
	}
}

void ACIBoss::SpiralStep()
{
	APawn* Player = SpiralTarget.Get();
	if (IsDead() || !Player || --SpiralShotsLeft < 0)
	{
		GetWorldTimerManager().ClearTimer(SpiralTimer);
		return;
	}
	const FVector Target = PlayerAimPoint(Player);
	const FVector Center = GetActorLocation() + FVector(0.0f, 0.0f, HoverHeight * 0.5f);
	const float Pitch = FMath::Atan2(Target.Z - Center.Z, FMath::Max(300.0f, FVector::Dist2D(Target, Center)));
	const int32 Arms = bEnraged ? 3 : 2;
	for (int32 a = 0; a < Arms; ++a)
	{
		const float Yaw = FMath::DegreesToRadians(SpiralAngle + 360.0f * a / Arms);
		const FVector Dir = FVector(FMath::Cos(Yaw) * FMath::Cos(Pitch), FMath::Sin(Yaw) * FMath::Cos(Pitch), FMath::Sin(Pitch));
		LaunchFireball(Center + Dir * (GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 40.0f), Dir, 1050.0f, SpiralDamage, 32.0f, 0.2f);
	}
	SpiralAngle += bEnraged ? 13.0f : 17.0f;
}

void ACIBoss::Slam(APawn* Player)
{
	const FVector Feet = GetActorLocation() - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - 20.0f);
	TArray<AActor*> Ignore;
	Ignore.Add(this);
	for (const TWeakObjectPtr<AActor>& M : Minions)
	{
		if (AActor* A = M.Get()) { Ignore.Add(A); }
	}
	UGameplayStatics::ApplyRadialDamage(this, SlamDamage, Feet, SlamRadius, UDamageType::StaticClass(), Ignore, this, GetController(), false, ECC_Visibility);
	if (FVector::Dist2D(Feet, Player->GetActorLocation()) <= SlamRadius)
	{
		if (ACharacter* Character = Cast<ACharacter>(Player))
		{
			const FVector Away = (Player->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			Character->LaunchCharacter(Away * 1100.0f + FVector(0.0f, 0.0f, 550.0f), true, true);
		}
	}
	TArray<UTexture2D*> Burst;
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6)) { Burst.Add(Tex); }
	for (int32 i = 0; i < 8; ++i)
	{
		const float A = 2.0f * PI * i / 8.0f;
		ACISpriteActor::SpawnFX(GetWorld(), Feet + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * SlamRadius * 0.5f + FVector(0, 0, 60),
			Burst, 0.06f, 260.0f, FLinearColor(0.4f, 0.9f, 1.0f), i == 0 ? 30000.0f : 0.0f);
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Boss_Slam")), Feet, 1.0f, 1.0f);
}

void ACIBoss::Summon(int32 Count)
{
	Minions.RemoveAll([](const TWeakObjectPtr<AActor>& M) { const ACIEnemy* E = Cast<ACIEnemy>(M.Get()); return !E || E->IsDead(); });
	Count = FMath::Min(Count, MaxMinions - Minions.Num());
	if (Count <= 0 || MinionTypes.Num() == 0)
	{
		return;
	}
	TArray<UTexture2D*> Burst;
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6)) { Burst.Add(Tex); }

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	for (int32 i = 0; i < Count; ++i)
	{
		const FString& Name = MinionTypes[FMath::RandRange(0, MinionTypes.Num() - 1)];
		UClass* Class = LoadClass<ACIEnemy>(nullptr, *FString::Printf(TEXT("/Game/ColdInferno/Enemies/BP_Enemy_%s.BP_Enemy_%s_C"), *Name, *Name));
		if (!Class)
		{
			continue;
		}
		const float A = 2.0f * PI * (i + 0.5f) / Count + FMath::FRandRange(-0.2f, 0.2f);
		const FVector Loc = GetActorLocation() + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * 450.0f
			- FVector(0.0f, 0.0f, GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - 120.0f);
		if (ACIEnemy* Minion = GetWorld()->SpawnActor<ACIEnemy>(Class, Loc, GetActorRotation(), Params))
		{
			Minion->bStartAwake = true;
			Minion->DropChance *= 0.5f;  // a boss fight should not become a loot fountain
			if (!Minion->GetController())
			{
				Minion->SpawnDefaultController();
			}
			Minions.Add(Minion);
			ACISpriteActor::SpawnFX(GetWorld(), Loc, Burst, 0.07f, 220.0f, FLinearColor(0.5f, 0.3f, 1.0f), 12000.0f);
		}
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Portal_Open")), GetActorLocation(), 0.8f, 1.6f);
}

void ACIBoss::Enrage()
{
	bEnraged = true;
	AttackCooldown *= 0.6f;
	WalkSpeed *= 1.3f;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	Say(FString::Printf(TEXT("%s \u00D6FKELEND\u0130!"), *BossName.ToString()));
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Boss_Roar")), 1.0f, 1.15f);
	NextSummon = 0.0f;  // next attack is a summon
}

float ACIBoss::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	// Minions and the boss's own fireballs do not hurt the boss.
	if (DamageCauser && (DamageCauser == this || DamageCauser->GetInstigator() == this || Cast<ACIEnemy>(DamageCauser)
		|| (DamageCauser->GetInstigator() && Cast<ACIEnemy>(DamageCauser->GetInstigator()))))
	{
		return 0.0f;
	}
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (!IsDead() && !bEnraged && GetHealthFraction() < 0.5f)
	{
		Enrage();
	}
	return Applied;
}

void ACIBoss::Die()
{
	GetWorldTimerManager().ClearAllTimersForObject(this);
	Super::Die();
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Boss_Death")), 1.0f, 1.0f);
	Say(FString::Printf(TEXT("%s YOK ED\u0130LD\u0130!"), *BossName.ToString()));
	for (const TWeakObjectPtr<AActor>& M : Minions)
	{
		if (ACIEnemy* Minion = Cast<ACIEnemy>(M.Get()))
		{
			if (!Minion->IsDead())
			{
				UGameplayStatics::ApplyDamage(Minion, 99999.0f, nullptr, nullptr, UDamageType::StaticClass());
			}
		}
	}
}
