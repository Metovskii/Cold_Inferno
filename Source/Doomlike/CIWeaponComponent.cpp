#include "CIWeaponComponent.h"
#include "CIEnemy.h"
#include "CIPickup.h"
#include "CIPlayerController.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIProjectile.h"
#include "PaperFlipbook.h"
#include "PaperFlipbookComponent.h"
#include "GameFramework/Character.h"
#include "CISpriteActor.h"
#include "CollisionQueryParams.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

namespace
{
	FCIWeaponDef MakeWeapon(const TCHAR* Art, const TCHAR* Name, ECIFireType Fire, ECIAmmoType AmmoType, float Damage,
		float Interval, int32 Frames, float FrameTime, const TCHAR* Sound)
	{
		FCIWeaponDef W;
		W.ArtName = Art;
		W.DisplayName = FText::FromString(Name);
		W.FireType = Fire;
		W.AmmoType = AmmoType;
		W.Damage = Damage;
		W.FireInterval = Interval;
		W.FireFrames = Frames;
		W.FrameTime = FrameTime;
		W.FireSound = Sound;
		return W;
	}

	FCollisionObjectQueryParams ShotObjects()
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
		Obj.AddObjectTypesToQuery(ECC_Pawn);
		Obj.AddObjectTypesToQuery(ECC_PhysicsBody);
		Obj.AddObjectTypesToQuery(ECC_Destructible);
		return Obj;
	}

	/** True for things a bullet should pass through: overlap-only triggers (pickups, inactive portals),
	 *  projectiles in flight and dead enemies' leftovers. Object-type traces report all of these as hits. */
	bool IgnoredByShots(const FHitResult& Hit)
	{
		const UPrimitiveComponent* Comp = Hit.GetComponent();
		const AActor* Actor = Hit.GetActor();
		if (!Comp || Hit.bStartPenetrating)
		{
			return true;
		}
		if (Comp->ComponentHasTag(TEXT("CIHitbox")))
		{
			const ACIEnemy* Owner = Cast<ACIEnemy>(Actor);
			return !Owner || Owner->IsDead();
		}
		if (Comp->GetCollisionResponseToChannel(ECC_WorldDynamic) != ECR_Block)
		{
			return true;
		}
		if (Actor && (Actor->IsA<ACIProjectile>() || Actor->IsA<ACIPickup>()))
		{
			return true;
		}
		if (const ACIEnemy* Enemy = Cast<ACIEnemy>(Actor))
		{
			return Enemy->IsDead();
		}
		// The project's original enemy Blueprint keeps its capsule after switching to its death flipbook.
		if (Actor && Actor->IsA<ACharacter>())
		{
			if (UPaperFlipbookComponent* Flipbook = const_cast<AActor*>(Actor)->FindComponentByClass<UPaperFlipbookComponent>())
			{
				const FString Name = GetNameSafe(Flipbook->GetFlipbook());
				if (Name.Contains(TEXT("Death")) || Name.Contains(TEXT("Dead")))
				{
					return true;
				}
			}
		}
		return false;
	}

	/** First real hit along a shot. A small sphere makes shots at sprite edges count. */
	bool TraceShot(UWorld* World, const FVector& Start, const FVector& End, float Radius, const FCollisionObjectQueryParams& Objects,
		const FCollisionQueryParams& Params, FHitResult& OutHit)
	{
		TArray<FHitResult> Hits;
		World->SweepMultiByObjectType(Hits, Start, End, FQuat::Identity, Objects, FCollisionShape::MakeSphere(Radius), Params);
		Hits.Sort([](const FHitResult& A, const FHitResult& B) { return A.Distance < B.Distance; });
		for (const FHitResult& Hit : Hits)
		{
			if (!IgnoredByShots(Hit))
			{
				OutHit = Hit;
				return true;
			}
		}
		return false;
	}
}

UCIWeaponComponent::UCIWeaponComponent()
{
	PrimaryComponentTick.bCanEverTick = true;

	FCIWeaponDef Pistol = MakeWeapon(TEXT("Pistol"), TEXT("Tabanca"), ECIFireType::Hitscan, ECIAmmoType::Bullets, 18.0f, 0.32f, 3, 0.06f, TEXT("S_Pistol_Fire"));
	Pistol.SpreadDegrees = 0.8f;
	Pistol.Range = 6000.0f;
	Pistol.Kick = 0.3f;

	FCIWeaponDef Shotgun = MakeWeapon(TEXT("Shotgun"), TEXT("Kesik Namlu"), ECIFireType::Hitscan, ECIAmmoType::Shells, 11.0f, 0.9f, 3, 0.09f, TEXT("S_Shotgun_Fire"));
	Shotgun.Pellets = 8;
	Shotgun.SpreadDegrees = 6.0f;
	Shotgun.Range = 3000.0f;
	Shotgun.Kick = 1.2f;
	Shotgun.ExtraSound = TEXT("S_Shotgun_Pump");  // break-action reload click
	Shotgun.ExtraSoundDelay = 0.45f;

	FCIWeaponDef MachineGun = MakeWeapon(TEXT("MachineGun"), TEXT("Makineli"), ECIFireType::Hitscan, ECIAmmoType::Belt, 13.0f, 0.085f, 2, 0.04f, TEXT("S_MachineGun_Fire"));
	MachineGun.SpreadDegrees = 2.2f;
	MachineGun.Range = 5000.0f;
	MachineGun.Kick = 0.25f;

	// v0.10.2: was 75 direct + 80 splash in 480 cm every 0.5 s: one shot killed every Kultist and Kosucu in a crowd.
	// Now a faster stream of smaller bursts: 2 hits for a Kultist, 3 for a Kosucu, splash only softens the crowd.
	FCIWeaponDef Plasma = MakeWeapon(TEXT("Plasma"), TEXT("Plazma Topu"), ECIFireType::Projectile, ECIAmmoType::Cells, 42.0f, 0.34f, 3, 0.06f, TEXT("S_Plasma_Fire"));
	// Area weapon: every shot bursts and hurts everything around the impact (full damage near the centre).
	Plasma.SplashDamage = 30.0f;
	Plasma.SplashRadius = 300.0f;
	Plasma.ProjectileSpeed = 2600.0f;
	Plasma.Kick = 0.6f;

	FCIWeaponDef Cryo = MakeWeapon(TEXT("Cryo"), TEXT("Kriyo Topu"), ECIFireType::Projectile, ECIAmmoType::Cells, 140.0f, 1.0f, 3, 0.09f, TEXT("S_Cryo_Fire"));
	Cryo.AmmoPerShot = 5;
	Cryo.SplashDamage = 60.0f;
	Cryo.SplashRadius = 320.0f;
	Cryo.ProjectileSpeed = 3400.0f;
	Cryo.FreezeSeconds = 2.5f;
	Cryo.Kick = 1.0f;
	Cryo.Shake = 0.6f;

	Pistol.Shake = 0.08f;
	Shotgun.Shake = 0.55f;
	MachineGun.Shake = 0.12f;
	Plasma.Shake = 0.25f;

	Weapons = { Pistol, Shotgun, MachineGun, Plasma, Cryo };
	Owned = { true, false, false, false, false };
	Ammo = { 0, 80, 0, 0, 0 };
	MaxAmmo = { 0, 150, 50, 200, 300 };   // v0.10.2: cells 120 -> 200 (lighter plasma)
}

void UCIWeaponComponent::BeginPlay()
{
	Super::BeginPlay();

	for (FCIWeaponDef& W : Weapons)
	{
		W.IdleTex = CIAssets::Texture(TEXT("Weapons"), FString::Printf(TEXT("T_%s_Idle_0"), *W.ArtName));
		W.FireTex.Reset();
		for (UTexture2D* Tex : CIAssets::Frames(TEXT("Weapons"), FString::Printf(TEXT("T_%s_Fire_"), *W.ArtName), W.FireFrames))
		{
			W.FireTex.Add(Tex);
		}
		W.FireSnd = CIAssets::Sound(W.FireSound);
		W.ExtraSnd = CIAssets::Sound(W.ExtraSound);
	}

	SwitchSound = CIAssets::Sound(TEXT("S_Weapon_Switch"));
	EmptySound = CIAssets::Sound(TEXT("S_Empty_Click"));
	HitWallSound = CIAssets::Sound(TEXT("S_Hit_Wall"));
	HitFleshSound = CIAssets::Sound(TEXT("S_Hit_Flesh"));
	BladeHitSound = CIAssets::Sound(TEXT("S_Blade_Hit"));
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_Impact_"), 3))
	{
		ImpactFrames.Add(Tex);
	}
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_Ichor_"), 3))
	{
		IchorFrames.Add(Tex);
	}

	while (Owned.Num() < Weapons.Num())
	{
		Owned.Add(false);
	}
	while (Ammo.Num() < 4)
	{
		Ammo.Add(0);
	}
	while (MaxAmmo.Num() < 4)
	{
		MaxAmmo.Add(999);
	}
}

float UCIWeaponComponent::Now() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0f;
}

AController* UCIWeaponComponent::GetOwnerController() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Pawn->GetController() : nullptr;
}

void UCIWeaponComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Swap weapons halfway through the lower/raise animation.
	if (Pending != INDEX_NONE && Now() - SwitchStart >= 0.15f)
	{
		Current = Pending;
		Pending = INDEX_NONE;
	}
	if (bTriggerHeld)
	{
		Fire();
	}
}

void UCIWeaponComponent::StartFire()
{
	bTriggerHeld = true;
	Fire();
}

void UCIWeaponComponent::StopFire()
{
	bTriggerHeld = false;
}

int32 UCIWeaponComponent::GetAmmo(ECIAmmoType Type) const
{
	const int32 I = static_cast<int32>(Type);
	return Ammo.IsValidIndex(I) ? Ammo[I] : 0;
}

bool UCIWeaponComponent::HasAmmoFor(int32 Index) const
{
	if (!Weapons.IsValidIndex(Index))
	{
		return false;
	}
	const FCIWeaponDef& W = Weapons[Index];
	return W.AmmoType == ECIAmmoType::None || GetAmmo(W.AmmoType) >= W.AmmoPerShot;
}

int32 UCIWeaponComponent::BestWeaponWithAmmo() const
{
	for (const int32 I : { WMachineGun, WShotgun, WPlasma, WCryo, WPistol })
	{
		if (IsOwned(I) && HasAmmoFor(I))
		{
			return I;
		}
	}
	return Current;
}

float UCIWeaponComponent::GetLowerAmount() const
{
	const float T = (Now() - SwitchStart) / 0.3f;
	if (T < 0.0f || T >= 1.0f)
	{
		return 0.0f;
	}
	return T < 0.5f ? T * 2.0f : (1.0f - T) * 2.0f;
}

UTexture2D* UCIWeaponComponent::GetCurrentFrame() const
{
	if (!Weapons.IsValidIndex(Current))
	{
		return nullptr;
	}
	const FCIWeaponDef& W = Weapons[Current];
	const float Elapsed = Now() - LastFireTime;
	if (Elapsed >= 0.0f && W.FrameTime > 0.0f && W.FireTex.Num() > 0)
	{
		const int32 Frame = FMath::FloorToInt(Elapsed / W.FrameTime);
		if (W.FireTex.IsValidIndex(Frame) && W.FireTex[Frame])
		{
			return W.FireTex[Frame];
		}
	}
	return W.IdleTex;
}

void UCIWeaponComponent::SelectWeapon(int32 Index)
{
	if (Index == Current && Pending != INDEX_NONE)
	{
		Pending = INDEX_NONE;   // v0.10.1: changing your mind mid-switch goes back to the weapon in hand
		return;
	}
	if (!IsOwned(Index) || Index == Current || Index == Pending)
	{
		return;
	}
	Pending = Index;
	SwitchStart = Now();
	LastFireTime = -100.0f;
	NextFireTime = FMath::Max(NextFireTime, SwitchStart + 0.3f);
	USoundBase* Equip = CIAssets::Sound(FString::Printf(TEXT("S_Equip_%s"), *Weapons[Index].ArtName));
	FCIAudio::Play2D(this, Equip ? Equip : SwitchSound.Get(), 0.85f);
}

void UCIWeaponComponent::CycleWeapon(int32 Direction)
{
	const int32 Num = Weapons.Num();
	const int32 From = Pending != INDEX_NONE ? Pending : Current;
	for (int32 Step = 1; Step < Num; ++Step)
	{
		const int32 I = ((From + Direction * Step) % Num + Num) % Num;
		if (IsOwned(I))
		{
			SelectWeapon(I);
			return;
		}
	}
}

bool UCIWeaponComponent::GiveAmmo(ECIAmmoType Type, int32 Amount)
{
	const int32 I = static_cast<int32>(Type);
	if (Type == ECIAmmoType::None || !Ammo.IsValidIndex(I) || !MaxAmmo.IsValidIndex(I) || Ammo[I] >= MaxAmmo[I])
	{
		return false;
	}
	Ammo[I] = FMath::Min(Ammo[I] + Amount, MaxAmmo[I]);
	return true;
}

bool UCIWeaponComponent::GiveWeapon(int32 Index, int32 AmmoAmount)
{
	if (!Weapons.IsValidIndex(Index))
	{
		return false;
	}
	const bool bNew = !IsOwned(Index);
	Owned[Index] = true;
	const bool bGotAmmo = GiveAmmo(Weapons[Index].AmmoType, AmmoAmount);
	if (bNew)
	{
		SelectWeapon(Index);
	}
	return bNew || bGotAmmo;
}

void UCIWeaponComponent::Fire()
{
	const float T = Now();
	if (Pending != INDEX_NONE || T < NextFireTime || !Weapons.IsValidIndex(Current))
	{
		return;
	}

	if (!HasAmmoFor(Current))
	{
		if (T - LastEmptyClick > 0.4f)
		{
			LastEmptyClick = T;
			FCIAudio::Play2D(this, EmptySound, 0.7f);
		}
		SelectWeapon(BestWeaponWithAmmo());
		return;
	}

	AController* Controller = GetOwnerController();
	if (!Controller)
	{
		return;
	}

	const FCIWeaponDef& W = Weapons[Current];
	if (W.AmmoType != ECIAmmoType::None)
	{
		Ammo[static_cast<int32>(W.AmmoType)] -= W.AmmoPerShot;
	}
	NextFireTime = T + W.FireInterval;
	LastFireTime = T;
	LastCombatTime = T;

	FVector Start;
	FRotator Aim;
	Controller->GetPlayerViewPoint(Start, Aim);

	FCIAudio::Play2D(this, W.FireSnd, 1.0f, FMath::FRandRange(0.96f, 1.04f));
	if (W.ExtraSnd)
	{
		ExtraSoundWeapon = Current;
		GetWorld()->GetTimerManager().SetTimer(ExtraSoundTimer, this, &UCIWeaponComponent::PlayExtraSound, W.ExtraSoundDelay, false);
	}

	switch (W.FireType)
	{
	case ECIFireType::Hitscan:
		FireHitscan(W, Start, Aim);
		break;
	case ECIFireType::Melee:
		FireMelee(W, Start, Aim);
		break;
	case ECIFireType::Projectile:
		FireProjectile(W, Start, Aim);
		break;
	}

	if (W.Shake > 0.0f)
	{
		if (ACIPlayerController* PC = Cast<ACIPlayerController>(Controller))
		{
			PC->AddShake(W.Shake);
		}
	}
	if (W.Kick > 0.0f)
	{
		// v0.10.1: SetControlRotation skips the camera's pitch clamp; looking straight up, a kick flipped the view
		FRotator Rot = Controller->GetControlRotation();
		Rot.Pitch = FMath::Min(FRotator::NormalizeAxis(Rot.Pitch) + W.Kick, 88.0f);
		Controller->SetControlRotation(Rot);
	}
}

void UCIWeaponComponent::PlayExtraSound()
{
	if (Weapons.IsValidIndex(ExtraSoundWeapon))
	{
		FCIAudio::Play2D(this, Weapons[ExtraSoundWeapon].ExtraSnd, 0.9f);
	}
}

bool UCIWeaponComponent::IsFlesh(const AActor* Actor)
{
	return Actor && (Actor->IsA<APawn>() || Actor->GetClass()->GetName().Contains(TEXT("Enemy")));
}

void UCIWeaponComponent::SpawnImpact(const FHitResult& Hit, bool bFlesh, bool bPlaySound)
{
	TArray<UTexture2D*> Frames;
	for (UTexture2D* Tex : bFlesh ? IchorFrames : ImpactFrames)
	{
		Frames.Add(Tex);
	}
	ACISpriteActor::SpawnFX(GetWorld(), Hit.ImpactPoint + Hit.ImpactNormal * 6.0f, Frames, 0.05f, bFlesh ? 40.0f : 24.0f);
	if (bPlaySound)
	{
		FCIAudio::PlayAt(this, bFlesh ? HitFleshSound : HitWallSound, Hit.ImpactPoint, 0.8f, FMath::FRandRange(0.9f, 1.1f));
	}
}

void UCIWeaponComponent::FireHitscan(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim)
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIHitscan), true, GetOwner());
	const FCollisionObjectQueryParams Objects = ShotObjects();

	TMap<AActor*, float> DamageByActor;
	TMap<AActor*, FHitResult> HitByActor;
	bool bSoundPlayed = false;

	for (int32 i = 0; i < FMath::Max(1, W.Pellets); ++i)
	{
		const FVector Dir = FMath::VRandCone(Aim.Vector(), FMath::DegreesToRadians(W.SpreadDegrees));
		FHitResult Hit;
		if (TraceShot(GetWorld(), Start, Start + Dir * W.Range, W.Pellets > 1 ? 6.0f : 10.0f, Objects, Params, Hit))
		{
			AActor* HitActor = Hit.GetActor();
			SpawnImpact(Hit, IsFlesh(HitActor), !bSoundPlayed);
			bSoundPlayed = true;
			if (HitActor)
			{
				DamageByActor.FindOrAdd(HitActor) += W.Damage;
				HitByActor.Add(HitActor, Hit);
			}
		}
	}

	AController* Controller = GetOwnerController();
	for (const TPair<AActor*, float>& Pair : DamageByActor)
	{
		if (IsValid(Pair.Key))
		{
			const ACIEnemy* Enemy = Cast<ACIEnemy>(Pair.Key);
			const bool bWasAlive = Enemy && !Enemy->IsDead();
			UGameplayStatics::ApplyPointDamage(Pair.Key, Pair.Value, Aim.Vector(), HitByActor[Pair.Key], Controller, GetOwner(), UDamageType::StaticClass());
			if (bWasAlive)
			{
				ACIPlayerController::ConfirmHit(this, Enemy->IsDead());
			}
		}
	}
}

void UCIWeaponComponent::FireMelee(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim)
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIMelee), false, GetOwner());
	FHitResult Hit;
	const bool bHit = GetWorld()->SweepSingleByObjectType(Hit, Start, Start + Aim.Vector() * W.Range, FQuat::Identity,
		ShotObjects(), FCollisionShape::MakeSphere(36.0f), Params);
	if (!bHit)
	{
		return;
	}
	AActor* HitActor = Hit.GetActor();
	const bool bFlesh = IsFlesh(HitActor);
	SpawnImpact(Hit, bFlesh, false);
	FCIAudio::PlayAt(this, BladeHitSound, Hit.ImpactPoint, 1.0f, FMath::FRandRange(0.9f, 1.1f));
	if (IsValid(HitActor))
	{
		UGameplayStatics::ApplyPointDamage(HitActor, W.Damage, Aim.Vector(), Hit, GetOwnerController(), GetOwner(), UDamageType::StaticClass());
	}
}

void UCIWeaponComponent::FireProjectile(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim)
{
	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = GetOwner();
	SpawnParams.Instigator = Cast<APawn>(GetOwner());
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	FVector SpawnLocation = Start + Aim.Vector() * 60.0f + FVector(0.0f, 0.0f, -12.0f);
	// v0.10.1: pressed against a wall the muzzle point lies inside or behind it, and the shot went through the wall
	FHitResult Block;
	FCollisionQueryParams BlockParams(SCENE_QUERY_STAT(CIMuzzle), false, GetOwner());
	if (GetWorld()->LineTraceSingleByChannel(Block, Start, SpawnLocation, ECC_Visibility, BlockParams))
	{
		SpawnLocation = Block.ImpactPoint - (SpawnLocation - Start).GetSafeNormal() * 8.0f;
	}
	if (ACIProjectile* Projectile = GetWorld()->SpawnActor<ACIProjectile>(ACIProjectile::StaticClass(), SpawnLocation, Aim, SpawnParams))
	{
		if (W.FreezeSeconds > 0.0f)
		{
			Projectile->SetLook(CIAssets::Frames(TEXT("FX"), TEXT("T_IceSpear_"), 4), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6),
				FLinearColor(0.55f, 0.9f, 1.0f), 44.0f);
			Projectile->FreezeSeconds = W.FreezeSeconds;
		}
		Projectile->Launch(Aim.Vector(), W.ProjectileSpeed, W.Damage, W.SplashDamage, W.SplashRadius);
	}
}
