#include "CIBoss.h"
#include "CILoc.h"
#include "PaperFlipbookComponent.h"
#include "CIAbilityComponent.h"
#include "CIProjectile.h"
#include "CIRun.h"
#include "Engine/DamageEvents.h"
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
	HeadshotMultiplier = 1.5f;  // bosses: a smaller bonus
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
	if (FCIRun::bShowcase && Kind == ECIBossKind::WinterKing)
	{
		BossName = FText::FromString(TEXT("KI\u015E KRALI'NIN YANSIMASI"));   // the real one waits in chapter 10
	}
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
		// The shield only makes sense once the player has an ability to break it with.
		if (bShieldPhases && FCIRun::Abilities != 0)
		{
			SetShield(true);
		}
	}
	const float Now = GetWorld()->GetTimeSeconds();

	if (Now < ChargeUntil && !IsFrozen())
	{
		AddMovementInput(ChargeDir, 1.0f);
		if (!bChargeHit)
		{
			if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
			{
				const FVector To = Player->GetActorLocation() - GetActorLocation();
				if (To.Size2D() < GetCapsuleComponent()->GetScaledCapsuleRadius() + 140.0f && FMath::Abs(To.Z) < 300.0f)
				{
					bChargeHit = true;
					UGameplayStatics::ApplyDamage(Player, ChargeDamage, GetController(), this, UDamageType::StaticClass());
					if (ACharacter* Character = Cast<ACharacter>(Player))
					{
						Character->LaunchCharacter(ChargeDir * 1300.0f + FVector(0.0f, 0.0f, 600.0f), true, true);
					}
					ACIPlayerController::ShakeAt(this, Player->GetActorLocation(), 1.2f, 600.0f);
				}
			}
		}
	}
	else if (bSuppressChase)
	{
		bSuppressChase = false;
		GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	}

	if (bShieldPhases && !bShield && ShieldBackAt > 0.0f && Now >= ShieldBackAt && FCIRun::Abilities != 0)
	{
		SetShield(true);
	}
	if (bShield && !IsFrozen())
	{
		const float Pulse = 0.5f + 0.5f * FMath::Sin(Now * 5.0f);
		Sprite->SetSpriteColor(FLinearColor(0.6f + 0.3f * Pulse, 0.95f, 1.6f + 0.6f * Pulse));
	}
}

void ACIBoss::SetShield(bool bOn)
{
	bShield = bOn;
	ShieldBackAt = bOn ? 0.0f : GetWorld()->GetTimeSeconds() + ShieldDownTime;
	if (bOn)
	{
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Shield_Up")), 1.0f, 1.0f);
		Say(CILoc::Printf(TEXT("%s KALKANINI KALDIRDI!  Sadece yetenekler k\u0131rar:  Q \u00B7 F \u00B7 R"), *CILoc::Tr(BossName.ToString())));
	}
	else
	{
		Sprite->SetSpriteColor(FLinearColor::White);
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Shield_Break")), 1.0f, 1.0f);
		Say(TEXT("KALKAN KIRILDI!  \u015Eimdi vur!"));
		ACISpriteActor::SpawnFX(GetWorld(), GetActorLocation(), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), 0.06f, 700.0f,
			FLinearColor(0.6f, 0.95f, 1.0f), 60000.0f);
		ACIPlayerController::ShakeAt(this, GetActorLocation(), 1.0f, 3000.0f);
	}
}

ACIProjectile* ACIBoss::Shot(const FVector& From, const FVector& Dir, float Speed, float Damage, float Size, float Splash)
{
	ACIProjectile* Ball = LaunchFireball(From, Dir, Speed, Damage, Size, Splash);
	if (Ball && !ShotFrames.IsEmpty())
	{
		Ball->SetLook(CIAssets::Frames(TEXT("FX"), ShotFrames, 4), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), ShotColor, Size);
	}
	return Ball;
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

void ACIBoss::ChoosePattern(APawn* Player, float Distance)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextSummon && AliveMinions() < MaxMinions)
	{
		Pattern = EPattern::Summon;
		NextSummon = Now + SummonInterval * (bEnraged ? 0.65f : 1.0f);
		return;
	}
	auto Pick = [this](std::initializer_list<EPattern> Calm, std::initializer_list<EPattern> Angry)
	{
		const std::initializer_list<EPattern>& List = bEnraged ? Angry : Calm;
		const int32 Index = Step % int32(List.size());
		++Step;
		return *(List.begin() + Index);
	};
	using P = EPattern;
	switch (Kind)
	{
	case ECIBossKind::Colossus:
		if (Distance < 700.0f) { Pattern = P::Slam; return; }
		Pattern = Pick({ P::Boulder, P::Charge, P::Boulder, P::Slam }, { P::Boulder, P::Charge, P::Boulder, P::Charge, P::Ring });
		if (Pattern == P::Slam && Distance > 1400.0f) { Pattern = P::Charge; }
		return;
	case ECIBossKind::Priestess:
		if (Distance < 600.0f) { Pattern = P::Teleport; return; }
		Pattern = Pick({ P::Homing, P::Teleport, P::DarkWave, P::Homing, P::Volley }, { P::Homing, P::DarkWave, P::Teleport, P::Homing, P::Spiral, P::DarkWave });
		return;
	case ECIBossKind::WinterKing:
		if (Distance < 700.0f) { Pattern = FMath::RandBool() ? P::Slam : P::Charge; return; }
		Pattern = Pick({ P::Volley, P::Boulder, P::Ring, P::Homing, P::Charge, P::Spiral, P::DarkWave },
			{ P::Ring, P::Homing, P::Boulder, P::Spiral, P::Charge, P::DarkWave, P::Volley, P::Homing });
		return;
	default:
		break;
	}
	if (Distance < 800.0f)
	{
		Pattern = P::Slam;  // punish standing close
		return;
	}
	Pattern = Pick({ P::Volley, P::Ring, P::Volley, P::Spiral }, { P::Ring, P::Spiral, P::Volley, P::Ring, P::Slam });
	if (Pattern == P::Slam && Distance > 1500.0f)
	{
		Pattern = P::Spiral;
	}
}

void ACIBoss::OnAttackChosen(APawn* Player)
{
	ChoosePattern(Player, FVector::Dist2D(GetActorLocation(), Player->GetActorLocation()));
	switch (Pattern)
	{
	case EPattern::Ring:
	case EPattern::DarkWave: AttackFlipbook = RingFlipbook ? RingFlipbook : CastFlipbook; break;
	case EPattern::Slam:
	case EPattern::Charge: AttackFlipbook = SlamFlipbook ? SlamFlipbook : CastFlipbook; break;
	case EPattern::Summon:
	case EPattern::Teleport: AttackFlipbook = SummonFlipbook ? SummonFlipbook : CastFlipbook; break;
	default: AttackFlipbook = CastFlipbook; break;
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Boss_Cast")), GetActorLocation(), 1.0f, bEnraged ? 1.15f : 1.0f);
}

void ACIBoss::Volley(APawn* Player)
{
	const FVector Target = PlayerAimPoint(Player);
	const FVector Muzzle = MuzzleLocation(Target);
	const FVector Aim = (Target - Muzzle).GetSafeNormal();
	const int32 Count = bEnraged ? 7 : 5;
	for (int32 i = 0; i < Count; ++i)
	{
		Shot(Muzzle, Aim.RotateAngleAxis((i - (Count - 1) * 0.5f) * 7.0f, FVector::UpVector), 1150.0f, VolleyDamage, 44.0f);   // v0.10.2: 1500 -> 1150, dodgeable at 950
	}
}

void ACIBoss::ThrowBoulders(APawn* Player, int32 Count)
{
	const float Gravity = 980.0f;
	for (int32 i = 0; i < Count; ++i)
	{
		// Aim around the player (and where they are running) so standing still is never safe.
		const FVector Lead = Player->GetVelocity() * FMath::FRandRange(0.3f, 0.9f);
		const FVector Target = Player->GetActorLocation() + Lead + (i == 0 ? FVector::ZeroVector : FVector(FMath::FRandRange(-350.0f, 350.0f), FMath::FRandRange(-350.0f, 350.0f), 0.0f));
		const FVector From = GetActorLocation() + FVector(0.0f, 0.0f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 0.8f);
		const FVector Flat = FVector(Target.X - From.X, Target.Y - From.Y, 0.0f);
		const float Horizontal = FMath::Max(Flat.Size(), 200.0f);
		const float FlightTime = FMath::Clamp(Horizontal / 1300.0f, 0.6f, 2.4f);
		const FVector Velocity = Flat / FlightTime + FVector(0.0f, 0.0f, (Target.Z - From.Z + 0.5f * Gravity * FlightTime * FlightTime) / FlightTime);
		ACIProjectile* Rock = LaunchFireball(From, Velocity.GetSafeNormal(), Velocity.Size(), BoulderDamage, 110.0f, 0.8f);
		if (Rock)
		{
			Rock->SetLook(CIAssets::Frames(TEXT("FX"), TEXT("T_Boulder_"), 4), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), FLinearColor(0.6f, 0.85f, 1.0f), 110.0f);
			Rock->SetGravity(1.0f);
			Rock->SetLife(6.0f);
		}
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Colossus_Throw")), GetActorLocation(), 1.0f, 1.0f);
}

void ACIBoss::StartCharge(APawn* Player)
{
	ChargeDir = (Player->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	ChargeUntil = GetWorld()->GetTimeSeconds() + (bEnraged ? 1.6f : 1.2f);
	bChargeHit = false;
	bSuppressChase = true;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed * 4.5f;
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Boss_Roar")), GetActorLocation(), 1.0f, 1.3f);
	ACIPlayerController::ShakeAt(this, GetActorLocation(), 0.6f, 2500.0f);
}

void ACIBoss::LaunchOrbs(APawn* Player, int32 Count)
{
	USceneComponent* Homing = Player->GetRootComponent();
	const FVector Center = GetActorLocation() + FVector(0.0f, 0.0f, HoverHeight * 0.5f + 60.0f);
	const FVector ToPlayer = (Player->GetActorLocation() - Center).GetSafeNormal2D();
	for (int32 i = 0; i < Count; ++i)
	{
		// Fan out sideways first, then curve in on the player.
		const float Spread = (i - (Count - 1) * 0.5f) * 28.0f;
		const FVector Dir = (ToPlayer.RotateAngleAxis(Spread, FVector::UpVector) + FVector(0.0f, 0.0f, 0.35f)).GetSafeNormal();
		ACIProjectile* Orb = LaunchFireball(Center + Dir * 120.0f, Dir, bEnraged ? 760.0f : 640.0f, OrbDamage, 56.0f, 0.3f);
		if (Orb)
		{
			Orb->SetLook(CIAssets::Frames(TEXT("FX"), TEXT("T_DarkOrb_"), 4), CIAssets::Frames(TEXT("FX"), TEXT("T_ShadowBurst_"), 5), FLinearColor(0.55f, 0.25f, 1.0f), 56.0f);
			Orb->SetHoming(Homing, bEnraged ? 2200.0f : 1600.0f);
			Orb->SetLife(5.5f);
		}
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Priestess_Cast")), GetActorLocation(), 1.0f, 1.0f);
}

void ACIBoss::Blink(APawn* Player)
{
	const FVector From = GetActorLocation();
	for (int32 Try = 0; Try < 14; ++Try)
	{
		const float A = FMath::FRandRange(0.0f, 2.0f * PI);
		const FVector Spot = Player->GetActorLocation() + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * FMath::FRandRange(1000.0f, 1500.0f);
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(CIBossBlink), false, this);
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Spot + FVector(0, 0, 400), Spot - FVector(0, 0, 1200), ECC_WorldStatic, Params))
		{
			continue;
		}
		// v0.10.1: land on the player's level only (not on a gallery roof or in a pit out of reach), and in sight
		const float PlayerFeet = Player->GetActorLocation().Z - Player->GetSimpleCollisionHalfHeight();
		if (FMath::Abs(Floor.ImpactPoint.Z - PlayerFeet) > 250.0f)
		{
			continue;
		}
		const FVector Dest = Floor.ImpactPoint + FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 10.0f);
		FCollisionQueryParams SightParams(SCENE_QUERY_STAT(CIBossBlinkSight), false, this);
		SightParams.AddIgnoredActor(Player);
		if (GetWorld()->LineTraceTestByChannel(Dest, Player->GetActorLocation(), ECC_Visibility, SightParams))
		{
			continue;
		}
		if (TeleportTo(Dest, GetActorRotation(), false, false))
		{
			const TArray<UTexture2D*> Smoke = CIAssets::Frames(TEXT("FX"), TEXT("T_ShadowBurst_"), 5);
			ACISpriteActor::SpawnFX(GetWorld(), From, Smoke, 0.07f, 520.0f, FLinearColor(0.5f, 0.2f, 0.9f), 20000.0f);
			ACISpriteActor::SpawnFX(GetWorld(), Dest, Smoke, 0.07f, 520.0f, FLinearColor(0.5f, 0.2f, 0.9f), 20000.0f);
			FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Shade_Blink")), Dest, 1.0f, 0.6f);
			break;
		}
	}
	// Strike from the new spot a moment later.
	TWeakObjectPtr<APawn> Target = Player;
	GetWorldTimerManager().SetTimer(BlinkTimer, FTimerDelegate::CreateWeakLambda(this, [this, Target]()
	{
		if (APawn* P = Target.Get())
		{
			if (!IsDead())
			{
				LaunchOrbs(P, bEnraged ? 3 : 2);
			}
		}
	}), 0.45f, false);
}

void ACIBoss::PerformAttack(APawn* Player)
{
	switch (Pattern)
	{
	case EPattern::Volley:
		Volley(Player);
		break;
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
	case EPattern::DarkWave:
	{
		// Slow, dense wall of orbs with a narrow gap, then a second one offset.
		FireRing(Player, bEnraged ? 30 : 24, FMath::FRandRange(0.0f, 360.0f), 3, 620.0f, OrbDamage);
		TWeakObjectPtr<APawn> Target = Player;
		GetWorldTimerManager().SetTimer(SecondRingTimer, FTimerDelegate::CreateWeakLambda(this, [this, Target]()
		{
			if (APawn* P = Target.Get())
			{
				if (!IsDead())
				{
					FireRing(P, bEnraged ? 30 : 24, FMath::FRandRange(0.0f, 360.0f), 3, 620.0f, OrbDamage);
				}
			}
		}), 0.9f, false);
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
	case EPattern::Boulder:
		ThrowBoulders(Player, bEnraged ? 5 : 3);
		break;
	case EPattern::Charge:
		StartCharge(Player);
		break;
	case EPattern::Homing:
		LaunchOrbs(Player, bEnraged ? 6 : 4);
		break;
	case EPattern::Teleport:
		Blink(Player);
		break;
	}
}

void ACIBoss::FireRing(APawn* Player, int32 Count, float AngleOffset, int32 GapSize, float Speed, float Damage)
{
	if (Damage < 0.0f)
	{
		Damage = RingDamage;
	}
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
		Shot(Center + Dir * (GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 40.0f), Dir, Speed, Damage, 40.0f, 0.2f);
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
		Shot(Center + Dir * (GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 40.0f), Dir, 900.0f, SpiralDamage, 32.0f, 0.2f);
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
			Minion->WakeUp();   // BeginPlay has already run, so bStartAwake would come too late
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
	Say(CILoc::Printf(TEXT("%s \u00D6FKELEND\u0130!"), *CILoc::Tr(BossName.ToString())));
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
	const bool bAbility = DamageEvent.DamageTypeClass && DamageEvent.DamageTypeClass->IsChildOf(UCIAbilityDamageType::StaticClass());
	if (bShield)
	{
		const float Now = GetWorld()->GetTimeSeconds();
		if (!bAbility)
		{
			if (Now >= NextShieldPing)
			{
				NextShieldPing = Now + 0.25f;
				FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Shield_Block")), GetActorLocation(), 0.8f, FMath::FRandRange(0.9f, 1.1f));
			}
			if (Now >= NextShieldHint)
			{
				NextShieldHint = Now + 6.0f;
				Say(TEXT("KALKAN!  Silahlar i\u015Flemiyor  \u00B7  yetenek kullan:  Q \u00B7 F \u00B7 R"));
			}
			return 0.0f;
		}
		SetShield(false);
	}
	if (bAbility && bShieldPhases)
	{
		DamageAmount *= 1.5f;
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
	ChargeUntil = 0.0f;
	bShield = false;
	Super::Die();
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Boss_Death")), 1.0f, 1.0f);
	Say(CILoc::Printf(TEXT("%s YOK ED\u0130LD\u0130!"), *CILoc::Tr(BossName.ToString())));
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
