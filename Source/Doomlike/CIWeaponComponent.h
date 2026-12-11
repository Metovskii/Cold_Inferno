#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CIWeaponComponent.generated.h"

class UTexture2D;
class USoundBase;

UENUM(BlueprintType)
enum class ECIAmmoType : uint8
{
	None,
	Bullets,
	Shells,
	Cells,
	/** Machine gun belt, separate from the pistol's bullets. */
	Belt
};

UENUM(BlueprintType)
enum class ECIFireType : uint8
{
	Hitscan,
	Projectile,
	Melee
};

/** One weapon: stats, art and sounds. Defaults are filled in UCIWeaponComponent's constructor and can be tuned in the editor. */
USTRUCT(BlueprintType)
struct FCIWeaponDef
{
	GENERATED_BODY()

	/** Texture prefix: T_<ArtName>_Idle_0 and T_<ArtName>_Fire_N in /Game/ColdInferno/Textures/Weapons. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	FString ArtName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	ECIFireType FireType = ECIFireType::Hitscan;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	ECIAmmoType AmmoType = ECIAmmoType::Bullets;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	int32 AmmoPerShot = 1;

	/** Damage per pellet (hitscan), per hit (melee) or on direct impact (projectile). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float Damage = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	int32 Pellets = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float SpreadDegrees = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float Range = 5000.0f;

	/** Seconds between shots. Holding the trigger keeps firing at this rate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float FireInterval = 0.3f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float ProjectileSpeed = 2600.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float SplashDamage = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float SplashRadius = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	int32 FireFrames = 3;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float FrameTime = 0.06f;

	/** Upward camera kick per shot, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float Kick = 0.0f;

	/** Camera shake when firing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float Shake = 0.0f;

	/** Projectile weapons: seconds the target is frozen (cryo cannon). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float FreezeSeconds = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	FString FireSound;

	/** Optional second sound (shotgun pump), played ExtraSoundDelay seconds after the shot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	FString ExtraSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon")
	float ExtraSoundDelay = 0.0f;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> IdleTex;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> FireTex;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> FireSnd;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> ExtraSnd;
};

/**
 * Doom-style weapon inventory: pistol, sawed-off shotgun, machine gun, plasma pistol.
 * Added to the player pawn at runtime by ACIPlayerController; drawn by UCIHUDWidget.
 */
UCLASS(ClassGroup = (ColdInferno), meta = (BlueprintSpawnableComponent))
class DOOMLIKE_API UCIWeaponComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCIWeaponComponent();

	static constexpr int32 WPistol = 0;
	static constexpr int32 WShotgun = 1;
	static constexpr int32 WMachineGun = 2;
	static constexpr int32 WPlasma = 3;
	static constexpr int32 WCryo = 4;
	static constexpr int32 NumWeapons = 5;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	TArray<FCIWeaponDef> Weapons;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	TArray<bool> Owned;

	/** Indexed by ECIAmmoType. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	TArray<int32> Ammo;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapons")
	TArray<int32> MaxAmmo;

	void StartFire();
	void StopFire();
	void SelectWeapon(int32 Index);
	void CycleWeapon(int32 Direction);

	/** Returns true if the pickup did something (new weapon or ammo that fit). */
	bool GiveWeapon(int32 Index, int32 AmmoAmount);
	bool GiveAmmo(ECIAmmoType Type, int32 Amount);

	// --- queried by the HUD ---
	UTexture2D* GetCurrentFrame() const;
	/** 0 = weapon fully raised, 1 = fully lowered (while switching). */
	float GetLowerAmount() const;
	int32 GetCurrentIndex() const { return Current; }
	const FCIWeaponDef* GetCurrentDef() const { return Weapons.IsValidIndex(Current) ? &Weapons[Current] : nullptr; }
	int32 GetAmmo(ECIAmmoType Type) const;
	int32 GetMaxAmmo(ECIAmmoType Type) const { const int32 I = static_cast<int32>(Type); return MaxAmmo.IsValidIndex(I) ? MaxAmmo[I] : 0; }
	bool IsOwned(int32 Index) const { return Owned.IsValidIndex(Index) && Owned[Index]; }
	float GetLastCombatTime() const { return LastCombatTime; }

protected:
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Fire();
	bool HasAmmoFor(int32 Index) const;
	int32 BestWeaponWithAmmo() const;
	void FireHitscan(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim);
	void FireMelee(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim);
	void FireProjectile(const FCIWeaponDef& W, const FVector& Start, const FRotator& Aim);
	void SpawnImpact(const FHitResult& Hit, bool bFlesh, bool bPlaySound);
	static bool IsFlesh(const AActor* Actor);
	AController* GetOwnerController() const;
	float Now() const;
	void PlayExtraSound();

	int32 Current = WPistol;
	int32 Pending = INDEX_NONE;
	float SwitchStart = -100.0f;
	bool bTriggerHeld = false;
	float NextFireTime = 0.0f;
	float LastFireTime = -100.0f;
	float LastEmptyClick = -100.0f;
	float LastCombatTime = -100.0f;
	int32 ExtraSoundWeapon = INDEX_NONE;
	FTimerHandle ExtraSoundTimer;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> SwitchSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> EmptySound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> HitWallSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> HitFleshSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> BladeHitSound;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> ImpactFrames;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> IchorFrames;
};
