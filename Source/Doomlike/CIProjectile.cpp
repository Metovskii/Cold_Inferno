#include "CIProjectile.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CISpriteActor.h"
#include "CIEnemy.h"
#include "CIPlayerController.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

ACIProjectile::ACIProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	InitialLifeSpan = 4.0f;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(10.0f);
	Collision->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Collision->SetNotifyRigidBodyCollision(true);
	Collision->SetCanEverAffectNavigation(false);
	SetRootComponent(Collision);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->UpdatedComponent = Collision;
	Movement->InitialSpeed = 2600.0f;
	Movement->MaxSpeed = 2600.0f;
	Movement->ProjectileGravityScale = 0.0f;
	Movement->bRotationFollowsVelocity = true;
	Movement->bShouldBounce = false;

	Sprite = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(Collision);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->CastShadow = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Collision);
	Light->SetIntensity(5000.0f);
	Light->SetLightColor(FLinearColor(0.3f, 0.9f, 1.0f));
	Light->SetAttenuationRadius(450.0f);
	Light->SetCastShadows(false);
}

void ACIProjectile::BeginPlay()
{
	Super::BeginPlay();

	Collision->OnComponentHit.AddDynamic(this, &ACIProjectile::OnHit);
	if (APawn* Shooter = GetInstigator())
	{
		Collision->IgnoreActorWhenMoving(Shooter, true);
	}

	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBall_"), 4))
	{
		Frames.Add(Tex);
	}
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6))
	{
		BurstFrames.Add(Tex);
	}
	ExplodeSound = CIAssets::Sound(TEXT("S_Plasma_Explode"));

	if (UMaterialInterface* Base = CIAssets::SpriteMaterial())
	{
		SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
		FMaterialSpriteElement Element;
		Element.Material = SpriteMID;
		Element.bSizeIsInScreenSpace = false;
		Element.BaseSizeX = 48.0f;
		Element.BaseSizeY = 48.0f;
		Sprite->SetElements({ Element });
		if (Frames.Num() > 0)
		{
			SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[0]);
		}
	}
}

void ACIProjectile::Launch(const FVector& Direction, float Speed, float InDirectDamage, float InSplashDamage, float InSplashRadius)
{
	DirectDamage = InDirectDamage;
	SplashDamage = InSplashDamage;
	SplashRadius = InSplashRadius;
	Movement->MaxSpeed = Speed;
	Movement->Velocity = Direction.GetSafeNormal() * Speed;
}

void ACIProjectile::SetHoming(USceneComponent* Target, float Acceleration)
{
	if (!Target)
	{
		return;
	}
	Movement->bIsHomingProjectile = true;
	Movement->HomingTargetComponent = Target;
	Movement->HomingAccelerationMagnitude = Acceleration;
}

void ACIProjectile::SetGravity(float Scale)
{
	Movement->ProjectileGravityScale = Scale;
	Movement->bRotationFollowsVelocity = true;
}

void ACIProjectile::SetLook(const TArray<UTexture2D*>& InFrames, const TArray<UTexture2D*>& InBurstFrames, FLinearColor InColor, float InSize)
{
	if (InFrames.Num() > 0)
	{
		Frames.Reset();
		for (UTexture2D* Tex : InFrames) { Frames.Add(Tex); }
	}
	if (InBurstFrames.Num() > 0)
	{
		BurstFrames.Reset();
		for (UTexture2D* Tex : InBurstFrames) { BurstFrames.Add(Tex); }
	}
	BurstColor = InColor;
	BurstSize = InSize * 2.0f;
	Light->SetLightColor(InColor);
	if (SpriteMID)
	{
		FMaterialSpriteElement Element;
		Element.Material = SpriteMID;
		Element.bSizeIsInScreenSpace = false;
		Element.BaseSizeX = InSize;
		Element.BaseSizeY = InSize;
		Sprite->SetElements({ Element });
		if (Frames.Num() > 0)
		{
			SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[0]);
		}
	}
}

void ACIProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	if (SpriteMID && Frames.Num() > 0)
	{
		const int32 Index = FMath::FloorToInt(Elapsed / 0.05f) % Frames.Num();
		SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[Index]);
	}
}

void ACIProjectile::OnHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComponent, FVector NormalImpulse, const FHitResult& Hit)
{
	if (OtherActor && OtherActor == GetInstigator())
	{
		return;
	}
	Explode(Hit.ImpactPoint + Hit.ImpactNormal * 10.0f, OtherActor);
}

void ACIProjectile::Explode(const FVector& Location, AActor* DirectTarget)
{
	if (bExploded)
	{
		return;
	}
	bExploded = true;

	AController* InstigatorController = GetInstigatorController();
	ACIEnemy* HitEnemy = Cast<ACIEnemy>(DirectTarget);
	const bool bPlayerShot = InstigatorController && InstigatorController->IsPlayerController();
	if (HitEnemy && FreezeSeconds > 0.0f)
	{
		HitEnemy->Freeze(FreezeSeconds);  // freeze first, so this hit already gets the shatter bonus
	}
	if (IsValid(DirectTarget) && DirectDamage > 0.0f)
	{
		const bool bWasAlive = HitEnemy && !HitEnemy->IsDead();
		UGameplayStatics::ApplyDamage(DirectTarget, DirectDamage, InstigatorController, this, UDamageType::StaticClass());
		if (bPlayerShot && bWasAlive)
		{
			ACIPlayerController::ConfirmHit(this, HitEnemy->IsDead());
		}
	}
	if (SplashDamage > 0.0f && SplashRadius > 0.0f)
	{
		TArray<AActor*> Ignore;
		if (APawn* Shooter = GetInstigator())
		{
			Ignore.Add(Shooter);
		}
		if (IsValid(DirectTarget))
		{
			Ignore.Add(DirectTarget);
		}
		// Full damage in the inner 40%, falling to a third at the edge. Enemies, crystals and cracked walls all take it.
		UGameplayStatics::ApplyRadialDamageWithFalloff(this, SplashDamage, SplashDamage * 0.33f, Location, SplashRadius * 0.4f, SplashRadius, 1.0f,
			UDamageType::StaticClass(), Ignore, this, InstigatorController, ECC_Visibility);
	}

	TArray<UTexture2D*> Burst;
	for (UTexture2D* Tex : BurstFrames)
	{
		Burst.Add(Tex);
	}
	// Pull the burst back along the flight path so a hit on the player does not fill the camera.
	const FVector FXLocation = Location - Movement->Velocity.GetSafeNormal() * 70.0f;
	ACISpriteActor::SpawnFX(GetWorld(), FXLocation, Burst, 0.06f, FMath::Max(BurstSize, SplashRadius * 0.85f), BurstColor, 12000.0f);
	FCIAudio::PlayAt(this, FreezeSeconds > 0.0f ? CIAssets::Sound(TEXT("S_Ice_Shatter")) : ExplodeSound.Get(), Location);
	ACIPlayerController::ShakeAt(this, Location, bPlayerShot ? 0.25f : 0.35f, 700.0f);
	Destroy();
}
