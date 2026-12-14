#include "CIEnemy.h"
#include "CIAbilityComponent.h"
#include "CIBoss.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIProjectile.h"
#include "CIPickup.h"
#include "CIPlayerController.h"
#include "CISpriteActor.h"
#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "PaperFlipbook.h"
#include "PaperFlipbookComponent.h"
#include "Materials/MaterialInterface.h"
#include "GameFramework/Character.h"

ACIEnemy::ACIEnemy()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(36.0f, 88.0f);

	Sprite = CreateDefaultSubobject<UPaperFlipbookComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(GetCapsuleComponent());
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->SetGenerateOverlapEvents(false);
	Sprite->CastShadow = false;
	Sprite->SetUsingAbsoluteRotation(true);

	ShotBox = CreateDefaultSubobject<UBoxComponent>(TEXT("ShotBox"));
	ShotBox->SetupAttachment(GetCapsuleComponent());
	ShotBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ShotBox->SetCanEverAffectNavigation(false);
	ShotBox->SetUsingAbsoluteRotation(true);
	ShotBox->SetGenerateOverlapEvents(false);
	ShotBox->ComponentTags.Add(TEXT("CIHitbox"));

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;

	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
}

void ACIEnemy::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (WalkFlipbook && Sprite->GetFlipbook() != WalkFlipbook)
	{
		Sprite->SetFlipbook(WalkFlipbook);
	}
	ApplyHitbox();
	UpdateSpritePlacement();
}

float ACIEnemy::VisualHeight() const
{
	// Height of the drawn body in the world (independent of the sheet's resolution).
	if (WalkFlipbook)
	{
		const float H = WalkFlipbook->GetRenderBounds().BoxExtent.Z * 2.0f * BodyScale;
		if (H > 1.0f)
		{
			return H;
		}
	}
	return 48.0f * BodyScale;
}

void ACIEnemy::ApplyHitbox()
{
	float Radius = CollisionRadius;
	float Half = CollisionHalfHeight;
	if (bAutoHitbox && WalkFlipbook)
	{
		// Sprites use a bottom-centre pivot: X is the width, Z the height, in sprite pixels.
		const FBoxSphereBounds Bounds = WalkFlipbook->GetRenderBounds();
		const float Width = Bounds.BoxExtent.X * 2.0f * BodyScale;
		const float Height = Bounds.BoxExtent.Z * 2.0f * BodyScale;
		if (Width > 1.0f && Height > 1.0f)
		{
			Radius = FMath::Clamp(Width * HitboxWidthShare * 0.5f, 20.0f, 160.0f);
			Half = FMath::Max(Radius + 1.0f, (Height + HoverHeight) * 0.5f * HitboxHeightShare);
		}
	}
	GetCapsuleComponent()->SetCapsuleSize(Radius, Half);

	if (bUseShotBox && !bDead)
	{
		// Seen only by the weapon's object query (Pawn type); ignores every channel, so it never blocks movement.
		ShotBox->SetCollisionObjectType(ECC_Pawn);
		ShotBox->SetCollisionResponseToAllChannels(ECR_Ignore);
		ShotBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		const float Height = FMath::Max(20.0f, ShotBoxTop - ShotBoxBottom);
		ShotBox->SetBoxExtent(FVector(30.0f, ShotBoxWidth * 0.5f, Height * 0.5f));
		ShotBox->SetRelativeLocation(FVector(0.0f, 0.0f, -Half + ShotBoxBottom + Height * 0.5f));
	}
	else
	{
		ShotBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void ACIEnemy::BeginPlay()
{
	Super::BeginPlay();

	MaxHealth *= UCIGameSettings::Get()->EnemyHealthScale();
	Health = MaxHealth;
	ApplyHitbox();
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;

	GrowlSound = CIAssets::Sound(TEXT("S_Enemy_Growl"));
	AttackSound = CIAssets::Sound(TEXT("S_Enemy_Attack"));
	PainSound = CIAssets::Sound(TEXT("S_Enemy_Pain"));
	DeathSound = CIAssets::Sound(TEXT("S_Enemy_Death"));
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_EnemyFire_"), 4)) { FireFrames.Add(Tex); }
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_EnemyBurst_"), 6)) { BurstFrames.Add(Tex); }
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_Ichor_"), 3)) { IchorFrames.Add(Tex); }
	if (GrowlOverride) { GrowlSound = GrowlOverride; }
	if (AttackOverride) { AttackSound = AttackOverride; }
	if (DeathOverride) { DeathSound = DeathOverride; }

	if (bFlyer)
	{
		UCharacterMovementComponent* Move = GetCharacterMovement();
		Move->SetMovementMode(MOVE_Flying);
		Move->MaxFlySpeed = WalkSpeed;
		Move->BrakingDecelerationFlying = 1200.0f;
		Move->GravityScale = 0.0f;
	}

	if (bGhostly)
	{
		if (UMaterialInterface* Translucent = LoadObject<UMaterialInterface>(nullptr, TEXT("/Paper2D/TranslucentUnlitSpriteMaterial.TranslucentUnlitSpriteMaterial")))
		{
			Sprite->SetMaterial(0, Translucent);
		}
	}
	NextTeleport = GetWorld()->GetTimeSeconds() + FMath::FRandRange(2.0f, TeleportInterval + 2.0f);

	BobTime = FMath::FRandRange(0.0f, 6.0f);
	NextGrowl = GetWorld()->GetTimeSeconds() + FMath::FRandRange(3.0f, 8.0f);
	bAwake = bStartAwake;
	SetState(EState::Chase);
	UpdateSpritePlacement();
}

float ACIEnemy::FlipbookLength(const UPaperFlipbook* Flipbook, float Fallback) const
{
	return Flipbook ? FMath::Max(Flipbook->GetTotalDuration(), 0.05f) : Fallback;
}

void ACIEnemy::ShowFlipbook(UPaperFlipbook* Flipbook, bool bLoop)
{
	if (!Flipbook)
	{
		return;
	}
	if (Sprite->GetFlipbook() != Flipbook)
	{
		Sprite->SetFlipbook(Flipbook);
	}
	Sprite->SetLooping(bLoop);
	Sprite->PlayFromStart();
}

void ACIEnemy::SetState(EState NewState)
{
	State = NewState;
	StateTime = 0.0f;
	switch (NewState)
	{
	case EState::Chase:
		ShowFlipbook(WalkFlipbook, true);
		break;
	case EState::Attack:
		bAttackLanded = false;
		if (AController* C = GetController()) { C->StopMovement(); }
		ShowFlipbook(AttackFlipbook ? AttackFlipbook.Get() : WalkFlipbook.Get(), false);
		break;
	case EState::Pain:
		if (AController* C = GetController()) { C->StopMovement(); }
		ShowFlipbook(PainFlipbook ? PainFlipbook.Get() : WalkFlipbook.Get(), false);
		break;
	case EState::Dead:
		ShowFlipbook(DeathFlipbook, false);
		break;
	}
}

void ACIEnemy::UpdateSpritePlacement()
{
	const float HalfHeight = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
	const float Bob = HoverHeight > 0.0f && !bDead ? FMath::Sin(BobTime * 2.0f) * 8.0f : 0.0f;
	const float Hover = bDead ? 0.0f : HoverHeight;
	Sprite->SetRelativeScale3D(FVector(BodyScale));
	Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, -HalfHeight + Hover + Bob));
}

void ACIEnemy::FaceCamera()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager)
	{
		return;
	}
	const FVector ToCamera = PC->PlayerCameraManager->GetCameraLocation() - GetActorLocation();
	// Paper2D sprites lie in the XZ plane and show their front to +Y.
	Sprite->SetWorldRotation(FRotator(0.0f, ToCamera.Rotation().Yaw - 90.0f, 0.0f));
	ShotBox->SetWorldRotation(FRotator(0.0f, ToCamera.Rotation().Yaw, 0.0f));
}

bool ACIEnemy::CanSee(const APawn* Player) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIEnemySight), false, this);
	Params.AddIgnoredActor(Player);
	const FVector Eye = GetActorLocation() + FVector(0.0f, 0.0f, 40.0f);
	FVector Target = Player->GetActorLocation();
	if (const AController* C = Player->GetController())
	{
		FRotator Unused;
		C->GetActorEyesViewPoint(Target, Unused);
	}
	return !GetWorld()->LineTraceTestByChannel(Eye, Target, ECC_Visibility, Params);
}

void ACIEnemy::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	FaceCamera();
	BobTime += DeltaSeconds;
	UpdateSpritePlacement();
	if (bDead)
	{
		return;
	}

	if (IsFrozen())
	{
		return;
	}
	if (bFrozenVisual)
	{
		// Thaw.
		bFrozenVisual = false;
		Sprite->SetSpriteColor(FLinearColor::White);
		Sprite->Play();
		SetState(EState::Chase);
	}

	StateTime += DeltaSeconds;
	if (bGhostly)
	{
		const float Alpha = State == EState::Attack ? 0.95f : 0.3f + 0.22f * (1.0f + FMath::Sin(BobTime * 3.1f)) * 0.5f + 0.12f * FMath::Sin(BobTime * 17.0f);
		Sprite->SetSpriteColor(FLinearColor(0.8f, 0.75f, 1.0f, FMath::Clamp(Alpha, 0.15f, 1.0f)));
	}
	if (AttackType == ECIEnemyAttack::Explode && State == EState::Attack)
	{
		// Fuse: flashes faster and faster until it blows.
		const float Rate = 6.0f + 30.0f * FMath::Clamp(StateTime / FMath::Max(0.1f, AttackWindup), 0.0f, 1.0f);
		const bool bHot = FMath::Sin(StateTime * Rate) > 0.0f;
		Sprite->SetSpriteColor(bHot ? FLinearColor(2.0f, 0.6f, 0.3f) : FLinearColor::White);
	}
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player)
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	const float Distance = FVector::Dist(GetActorLocation(), Player->GetActorLocation());

	if (Now >= NextSightCheck)
	{
		NextSightCheck = Now + 0.2f;
		bCachedSight = Distance <= SightRange && CanSee(Player);
	}

	if (!bAwake)
	{
		if (!bCachedSight)
		{
			return;
		}
		bAwake = true;
		FCIAudio::PlayAt(this, GrowlSound, GetActorLocation(), 1.0f, VoicePitch);
	}

	switch (State)
	{
	case EState::Chase:
		if (bCachedSight && Distance <= AttackRange && Now >= NextAttackTime)
		{
			OnAttackChosen(Player);
			SetState(EState::Attack);
			FCIAudio::PlayAt(this, AttackSound, GetActorLocation(), 0.9f, VoicePitch);
			break;
		}
		if (bTeleporter && Now >= NextTeleport && Distance > 650.0f && Distance < SightRange)
		{
			NextTeleport = Now + TeleportInterval * FMath::FRandRange(0.7f, 1.3f);
			if (TryTeleportNear(Player, 260.0f, 420.0f))
			{
				NextAttackTime = FMath::Max(NextAttackTime, Now + 0.35f);  // a beat to react after it appears
				break;
			}
		}
		ChasePlayer(Player, Distance, bCachedSight);
		if (Now >= NextGrowl)
		{
			NextGrowl = Now + FMath::FRandRange(5.0f, 11.0f);
			FCIAudio::PlayAt(this, GrowlSound, GetActorLocation(), 0.8f, VoicePitch * FMath::FRandRange(0.95f, 1.05f));
		}
		break;

	case EState::Attack:
		if (bFlyer && !bAttackLanded)
		{
			// Dive at the player's face.
			AddMovementInput((PlayerAimPoint(Player) - GetActorLocation()).GetSafeNormal(), 1.0f);
		}
		if (!bAttackLanded && StateTime >= AttackWindup)
		{
			bAttackLanded = true;
			PerformAttack(Player);
		}
		if (StateTime >= FMath::Max(FlipbookLength(AttackFlipbook, 0.5f), AttackWindup + 0.15f))
		{
			NextAttackTime = Now + AttackCooldown * FMath::FRandRange(0.8f, 1.25f);
			SetState(EState::Chase);
		}
		break;

	case EState::Pain:
		if (StateTime >= 0.28f)
		{
			SetState(EState::Chase);
		}
		break;

	default:
		break;
	}
}

void ACIEnemy::ChasePlayer(APawn* Player, float Distance, bool bCanSee)
{
	if (bSuppressChase)
	{
		return;
	}
	AAIController* AI = Cast<AAIController>(GetController());
	const FVector ToPlayer = (Player->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();

	if (bFlyer)
	{
		// Circle above the player's head; the swarm spreads out because each bat has its own phase.
		const FVector Side = FVector::CrossProduct(ToPlayer, FVector::UpVector);
		const FVector Target = Player->GetActorLocation() + FVector(0.0f, 0.0f, FlyHeight + FMath::Sin(BobTime * 1.7f) * 60.0f)
			+ Side * FMath::Sin(BobTime * 0.9f) * 260.0f - ToPlayer * 180.0f;
		AddMovementInput((Target - GetActorLocation()).GetSafeNormal(), 1.0f);
		return;
	}

	// v0.10.1: seeing the player is not enough to walk at them - on another level (a gallery, a bridge, a roof walk)
	// the straight line runs into the wall under it, so the nav mesh finds the stairs instead.
	const float Rise = FMath::Abs(Player->GetActorLocation().Z - GetActorLocation().Z);
	const bool bSameLevel = Rise < 160.0f;
	if (bCanSee && bSameLevel)
	{
		if (AI)
		{
			AI->StopMovement();
		}
		if (KeepDistance > 0.0f && Distance < KeepDistance)
		{
			// Ranged enemies circle the player instead of walking into the player's face.
			const float Side = FMath::Sin(BobTime * 0.7f) > 0.0f ? 1.0f : -1.0f;
			AddMovementInput(FVector::CrossProduct(ToPlayer, FVector::UpVector) * Side - ToPlayer * 0.3f, 1.0f);
		}
		else
		{
			AddMovementInput(ToPlayer, 1.0f);
		}
		return;
	}

	// Out of sight (or on another level): walk around obstacles on the nav mesh.
	const float Now = GetWorld()->GetTimeSeconds();
	if (AI && Now >= NextRepath)
	{
		NextRepath = Now + 0.5f;
		const EPathFollowingRequestResult::Type Result = AI->MoveToActor(Player, 60.0f, true, true, true);
		bNoPath = Result == EPathFollowingRequestResult::Failed;
	}
	if (bNoPath && bCanSee)
	{
		// No path at all (no nav mesh yet, or the player stands where no one can walk): at least close in.
		AddMovementInput(ToPlayer, 1.0f);
	}
}

void ACIEnemy::PerformAttack(APawn* Player)
{
	AController* MyController = GetController();
	const FVector Origin = GetActorLocation();

	switch (AttackType)
	{
	case ECIEnemyAttack::Melee:
		if (FVector::Dist(Origin, Player->GetActorLocation()) <= AttackRange + 70.0f && CanSee(Player))
		{
			UGameplayStatics::ApplyDamage(Player, AttackDamage, MyController, this, UDamageType::StaticClass());
			PushPlayer(Player, 0.25f);
		}
		break;

	case ECIEnemyAttack::Projectile:
	{
		const FVector Target = PlayerAimPoint(Player);
		const FVector Muzzle = MuzzleLocation(Target);
		const FVector Aim = (Target - Muzzle).GetSafeNormal();
		const int32 Count = FMath::Max(1, ProjectileCount);
		for (int32 i = 0; i < Count; ++i)
		{
			const float Offset = (i - (Count - 1) * 0.5f) * ProjectileSpreadDegrees;
			LaunchFireball(Muzzle, Aim.RotateAngleAxis(Offset, FVector::UpVector), ProjectileSpeed, AttackDamage);
		}
		break;
	}

	case ECIEnemyAttack::Explode:
		Blast(AttackDamage);
		if (!bDead)
		{
			Health = 0.0f;
			Die();
		}
		break;

	case ECIEnemyAttack::Stomp:
	{
		const FVector Feet = Origin - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - 20.0f);
		TArray<AActor*> Ignore;
		Ignore.Add(this);
		UGameplayStatics::ApplyRadialDamage(this, AttackDamage, Feet, StompRadius, UDamageType::StaticClass(),
			Ignore, this, MyController, false, ECC_Visibility);
		if (FVector::Dist(Feet, Player->GetActorLocation()) <= StompRadius + 60.0f)
		{
			PushPlayer(Player, 0.6f);
		}
		ACIPlayerController::ShakeAt(this, Feet, 1.0f, StompRadius * 3.0f);
		TArray<UTexture2D*> Burst;
		for (UTexture2D* Tex : BurstFrames) { Burst.Add(Tex); }
		ACISpriteActor::SpawnFX(GetWorld(), Feet + FVector(0.0f, 0.0f, 40.0f), Burst, 0.07f, StompRadius * 0.9f, FLinearColor(1.0f, 0.5f, 0.15f), 15000.0f);
		FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Plasma_Explode")), Feet, 1.0f, 0.6f);
		break;
	}
	}
}

void ACIEnemy::Blast(float Damage)
{
	if (bBlasted)
	{
		return;
	}
	bBlasted = true;
	const FVector Center = GetActorLocation();
	TArray<AActor*> Ignore;
	Ignore.Add(this);
	UGameplayStatics::ApplyRadialDamageWithFalloff(this, Damage, Damage * 0.3f, Center, StompRadius * 0.4f, StompRadius, 1.0f,
		UDamageType::StaticClass(), Ignore, this, GetController(), ECC_Visibility);
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		if (FVector::Dist(Center, Player->GetActorLocation()) <= StompRadius)
		{
			PushPlayer(Player, 0.5f);
		}
	}
	ACISpriteActor::SpawnFX(GetWorld(), Center, CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), 0.06f, StompRadius * 1.1f,
		FLinearColor(0.5f, 0.9f, 1.0f), 40000.0f);
	ACISpriteActor::SpawnFX(GetWorld(), Center + FVector(0, 0, 40), CIAssets::Frames(TEXT("FX"), TEXT("T_EnemyBurst_"), 6), 0.06f, StompRadius * 0.8f,
		FLinearColor(1.0f, 0.6f, 0.2f), 0.0f);
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Bomber_Explode")), Center, 1.0f, FMath::FRandRange(0.93f, 1.07f));
	ACIPlayerController::ShakeAt(this, Center, 1.2f, StompRadius * 4.0f);
}

bool ACIEnemy::TryTeleportNear(const APawn* Player, float MinDist, float MaxDist)
{
	const FVector From = GetActorLocation();
	const float BaseYaw = Player->GetControlRotation().Yaw + 180.0f;  // behind or beside the player
	for (int32 Try = 0; Try < 6; ++Try)
	{
		const float Yaw = FMath::DegreesToRadians(BaseYaw + FMath::FRandRange(-110.0f, 110.0f));
		const FVector Spot = Player->GetActorLocation() + FVector(FMath::Cos(Yaw), FMath::Sin(Yaw), 0.0f) * FMath::FRandRange(MinDist, MaxDist);
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(CIBlink), false, this);
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Spot + FVector(0, 0, 200), Spot - FVector(0, 0, 600), ECC_WorldStatic, Params))
		{
			continue;
		}
		// v0.10.1: stay on the player's level - no blinking onto a roof or a gallery the player is not on
		const float PlayerFeet = Player->GetActorLocation().Z - Player->GetSimpleCollisionHalfHeight();
		if (FMath::Abs(Floor.ImpactPoint.Z - PlayerFeet) > 120.0f)
		{
			continue;
		}
		const FVector Dest = Floor.ImpactPoint + FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 5.0f);
		if (TeleportTo(Dest, GetActorRotation(), false, false))
		{
			const TArray<UTexture2D*> Smoke = CIAssets::Frames(TEXT("FX"), TEXT("T_ShadowBurst_"), 5);
			ACISpriteActor::SpawnFX(GetWorld(), From, Smoke, 0.06f, 200.0f, FLinearColor(0.4f, 0.2f, 0.8f), 6000.0f);
			ACISpriteActor::SpawnFX(GetWorld(), Dest, Smoke, 0.06f, 200.0f, FLinearColor(0.4f, 0.2f, 0.8f), 6000.0f);
			FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Shade_Blink")), Dest, 1.0f, FMath::FRandRange(0.9f, 1.1f));
			return true;
		}
	}
	return false;
}

FVector ACIEnemy::PlayerAimPoint(const APawn* Player) const
{
	FVector Target = Player->GetActorLocation();
	if (const AController* C = Player->GetController())
	{
		FRotator Unused;
		C->GetActorEyesViewPoint(Target, Unused);
		Target.Z -= 25.0f;
	}
	return Target;
}

FVector ACIEnemy::MuzzleLocation(const FVector& Target) const
{
	const FVector Origin = GetActorLocation();
	return Origin + FVector(0.0f, 0.0f, HoverHeight * 0.5f + GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() * 0.3f)
		+ (Target - Origin).GetSafeNormal2D() * (GetCapsuleComponent()->GetUnscaledCapsuleRadius() + 30.0f);
}

ACIProjectile* ACIEnemy::LaunchFireball(const FVector& From, const FVector& Direction, float Speed, float Damage, float Size, float SplashShare)
{
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.Instigator = this;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACIProjectile* Ball = GetWorld()->SpawnActor<ACIProjectile>(ACIProjectile::StaticClass(), From, Direction.Rotation(), Params);
	if (Ball)
	{
		TArray<UTexture2D*> Fire, Burst;
		for (UTexture2D* Tex : FireFrames) { Fire.Add(Tex); }
		for (UTexture2D* Tex : BurstFrames) { Burst.Add(Tex); }
		Ball->SetLook(Fire, Burst, FLinearColor(0.35f, 1.0f, 0.3f), Size);
		Ball->Launch(Direction, Speed, Damage, Damage * SplashShare, 110.0f);
	}
	return Ball;
}

void ACIEnemy::DropLoot()
{
	const FVector Feet = GetActorLocation() - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - 40.0f);
	for (int32 i = 0; i < GuaranteedDrops.Num(); ++i)
	{
		const float Angle = 2.0f * PI * i / FMath::Max(1, GuaranteedDrops.Num());
		ACIPickup::SpawnDrop(GetWorld(), GuaranteedDrops[i], Feet + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0f) * 120.0f, 0);
	}
	const float Chance = DropChance * UCIGameSettings::Get()->SupplyScale();
	for (int32 Roll = 0; Roll < FMath::Max(1, DropRolls); ++Roll)
	{
		if (FMath::FRand() < Chance)
		{
			int32 Amount = 0;
			const ECIPickupType Type = ACIPickup::RandomDropType(this, Amount);
			const FVector Offset = Roll == 0 ? FVector::ZeroVector : FVector(FMath::FRandRange(-90.0f, 90.0f), FMath::FRandRange(-90.0f, 90.0f), 0.0f);
			ACIPickup::SpawnDrop(GetWorld(), Type, Feet + Offset, Amount);
		}
	}
}

void ACIEnemy::PushPlayer(APawn* Player, float UpShare)
{
	if (Knockback <= 0.0f)
	{
		return;
	}
	if (ACharacter* Character = Cast<ACharacter>(Player))
	{
		const FVector Away = (Player->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		Character->LaunchCharacter(Away * Knockback + FVector(0.0f, 0.0f, Knockback * UpShare), true, true);
	}
}

bool ACIEnemy::IsFrozen() const
{
	return !bDead && GetWorld() && GetWorld()->GetTimeSeconds() < FrozenUntil;
}

void ACIEnemy::Freeze(float Seconds)
{
	if (bDead || Seconds <= 0.0f)
	{
		return;
	}
	FrozenUntil = FMath::Max(FrozenUntil, GetWorld()->GetTimeSeconds() + Seconds * FreezeResistance);
	bFrozenVisual = true;
	GetCharacterMovement()->StopMovementImmediately();
	if (AController* C = GetController()) { C->StopMovement(); }
	Sprite->Stop();
	Sprite->SetSpriteColor(FLinearColor(0.55f, 0.85f, 1.4f));
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Cryo_Hit")), GetActorLocation(), 1.0f, 1.0f);
}

bool ACIEnemy::IsHeadHit(const FVector& Point) const
{
	if (!ShotBox || Point.IsNearlyZero())
	{
		return false;
	}
	const FBoxSphereBounds Bounds = ShotBox->Bounds;
	const float Top = Bounds.Origin.Z + Bounds.BoxExtent.Z;
	const float Height = 2.0f * Bounds.BoxExtent.Z;
	return Height > 1.0f && Point.Z >= Top - Height * HeadShare && Point.Z <= Top + 20.0f;
}

float ACIEnemy::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	// No friendly fire: enemy fireballs, stomps and boss rings only hurt the player.
	if (DamageCauser && DamageCauser != this && (Cast<ACIEnemy>(DamageCauser) || Cast<ACIEnemy>(DamageCauser->GetInstigator())))
	{
		return 0.0f;
	}
	if (IsFrozen())
	{
		DamageAmount *= 1.5f;  // shatter bonus
	}
	if (!bDead && DamageEvent.IsOfType(FPointDamageEvent::ClassID))
	{
		const FPointDamageEvent& Point = static_cast<const FPointDamageEvent&>(DamageEvent);
		if (IsHeadHit(Point.HitInfo.ImpactPoint))
		{
			DamageAmount *= HeadshotMultiplier;
			if (EventInstigator && EventInstigator->IsPlayerController())
			{
				ACIPlayerController::NotifyHeadshot(this);
			}
		}
	}
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	bLastHitByAbility = DamageEvent.DamageTypeClass && DamageEvent.DamageTypeClass->IsChildOf(UCIAbilityDamageType::StaticClass());
	if (bDead || Applied <= 0.0f)
	{
		return Applied;
	}

	Health -= Applied;
	bAwake = true;
	if (Health <= 0.0f)
	{
		Die();
		return Applied;
	}

	if (!IsFrozen() && State != EState::Pain && FMath::FRand() < PainChance)
	{
		SetState(EState::Pain);
		FCIAudio::PlayAt(this, PainSound, GetActorLocation(), 0.9f, VoicePitch * FMath::FRandRange(0.95f, 1.08f));
	}
	return Applied;
}

void ACIEnemy::Die()
{
	const bool bShatter = IsFrozen();
	if (AttackType == ECIEnemyAttack::Explode && !bBlasted)
	{
		Blast(AttackDamage * DeathBlastShare);
	}
	bDead = true;
	Sprite->SetSpriteColor(FLinearColor::White);
	Sprite->Play();
	SetState(EState::Dead);

	ShotBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (bFlyer)
	{
		// Bats drop to the floor: keep colliding with the level only.
		UCapsuleComponent* Capsule = GetCapsuleComponent();
		Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
		Capsule->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		GetCharacterMovement()->GravityScale = 1.5f;
		GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	else
	{
		GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		GetCharacterMovement()->StopMovementImmediately();
		GetCharacterMovement()->DisableMovement();
	}
	if (AController* C = GetController())
	{
		C->StopMovement();
		C->UnPossess();
		C->Destroy();
	}

	if (bShatter)
	{
		ACISpriteActor::SpawnFX(GetWorld(), GetActorLocation(), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), 0.06f, 1.45f * VisualHeight(), FLinearColor(0.5f, 0.9f, 1.0f), 9000.0f);
		FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Ice_Shatter")), GetActorLocation(), 1.0f, 1.0f);
	}
	else
	{
		TArray<UTexture2D*> Ichor;
		for (UTexture2D* Tex : IchorFrames) { Ichor.Add(Tex); }
		ACISpriteActor::SpawnFX(GetWorld(), GetActorLocation(), Ichor, 0.08f, 0.54f * VisualHeight());
	}
	FCIAudio::PlayAt(this, DeathSound, GetActorLocation(), 1.0f, VoicePitch);
	DropLoot();
	if (HealthBurst > 0)
	{
		// Health pinata: a ring of small potions as a reward for felling a big one.
		const FVector Feet = GetActorLocation() - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - 40.0f);
		for (int32 i = 0; i < HealthBurst; ++i)
		{
			const float A = 2.0f * PI * i / HealthBurst + FMath::FRandRange(-0.2f, 0.2f);
			ACIPickup::SpawnDrop(GetWorld(), ECIPickupType::Health, Feet + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * FMath::FRandRange(110.0f, 190.0f), 5);
		}
		FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Health_Burst")), Feet, 1.0f, 1.0f);
	}
	ACIPlayerController::NotifyKill(bLastHitByAbility, IsA(ACIBoss::StaticClass()));

	OnDied.Broadcast(this);
}
