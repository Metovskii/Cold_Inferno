#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "CIPickup.h"
#include "CIEnemy.generated.h"

class UPaperFlipbook;
class UPaperFlipbookComponent;
class UBoxComponent;
class USoundBase;
class UTexture2D;
class ACIEnemy;

UENUM(BlueprintType)
enum class ECIEnemyAttack : uint8
{
	/** Hits the player when close (Kosucu Iblis). */
	Melee,
	/** Throws fireballs (Kultist, Pas Rahibi). */
	Projectile,
	/** Slams the ground and damages everything around it (Pas Devi). */
	Stomp,
	/** Runs up, lights its fuse and blows itself up (Buz Bombacisi). */
	Explode
};

DECLARE_MULTICAST_DELEGATE_OneParam(FCIEnemyEvent, ACIEnemy*);

/**
 * Sprite enemy built the same way as the project's BP_Enemy: a Character with a Paper2D flipbook that
 * always faces the player, chasing with an AIController. Adds health, pain, attacks and a death animation.
 * Make a Blueprint child per enemy type and assign the flipbooks (cold_inferno_enemies.py does this).
 */
UCLASS(Blueprintable)
class DOOMLIKE_API ACIEnemy : public ACharacter
{
	GENERATED_BODY()

public:
	ACIEnemy();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UPaperFlipbookComponent> Sprite;

	/** Flat box that turns with the sprite and takes the player's shots (big enemies: a capsule cuts off their corners). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Enemy|Hitbox")
	TObjectPtr<UBoxComponent> ShotBox;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flipbooks")
	TObjectPtr<UPaperFlipbook> WalkFlipbook;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flipbooks")
	TObjectPtr<UPaperFlipbook> AttackFlipbook;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flipbooks")
	TObjectPtr<UPaperFlipbook> PainFlipbook;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flipbooks")
	TObjectPtr<UPaperFlipbook> DeathFlipbook;

	/** Sprite height multiplier (sprites are imported at 1 pixel = 1 unit). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float BodyScale = 3.5f;

	/** Size the capsule from the walk flipbook so shots hit what the player sees. Off = use the two values below. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	bool bAutoHitbox = true;

	/** Share of the sprite's width that counts as body (sprites have empty space at the sides). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float HitboxWidthShare = 0.7f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float HitboxHeightShare = 0.95f;

	/** Use ShotBox for shots. Then the capsule is only for movement and can stay narrow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	bool bUseShotBox = false;

	/** Width of the drawn body in world units. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float ShotBoxWidth = 100.0f;

	/** Bottom and top of the drawn body above the feet, in world units. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float ShotBoxBottom = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float ShotBoxTop = 180.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Hitbox")
	float CollisionRadius = 36.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float CollisionHalfHeight = 88.0f;

	/** Visual hover height and bob (Pas Rahibi floats). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float HoverHeight = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float MaxHealth = 60.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float WalkSpeed = 350.0f;

	/** Chance (0-1) that a hit interrupts the enemy with its pain frame. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float PainChance = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	ECIEnemyAttack AttackType = ECIEnemyAttack::Melee;

	/** Start attacking when the player is this close. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float AttackRange = 170.0f;

	/** Ranged enemies stop walking closer than this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float KeepDistance = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float AttackDamage = 12.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float AttackCooldown = 1.2f;

	/** How hard a melee hit or stomp pushes the player away (0 = no push). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float Knockback = 0.0f;

	/** Seconds into the attack animation when the hit lands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float AttackWindup = 0.3f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float ProjectileSpeed = 1100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	int32 ProjectileCount = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float ProjectileSpreadDegrees = 8.0f;

	/** v0.10.2: cycles through three ranged patterns (wide fan, quick aimed burst, homing orbs) instead of one volley. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	bool bPatternAttacks = false;

	/** v0.10.2 summoner: every HelperInterval seconds while alive and awake, calls HelperCount enemies of HelperTypes
	 *  (BP_Enemy_<name>) next to itself, as long as fewer than HelperMax of its own are alive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Summon")
	TArray<FString> HelperTypes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Summon")
	int32 HelperCount = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Summon")
	float HelperInterval = 8.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Summon")
	int32 HelperMax = 6;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Attack")
	float StompRadius = 320.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float SightRange = 4000.0f;

	/** Pitch of the shared enemy sounds, so each type sounds different. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float VoicePitch = 1.0f;

	/** Chance (0-1) to drop a small ammo, health or armour pickup on death. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Loot")
	float DropChance = 0.6f;

	/** How many times DropChance is rolled on death (big enemies drop more). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Loot")
	int32 DropRolls = 1;

	/** Always dropped on death (bosses). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Loot")
	TArray<ECIPickupType> GuaranteedDrops;

	/** Flies (ice bat): ignores the nav mesh, keeps above the player's head and dives in to bite. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flying")
	bool bFlyer = false;

	/** Height above the player's feet a flyer circles at. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Flying")
	float FlyHeight = 220.0f;

	/** Small health pickups scattered on death (Pas Devi). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Loot")
	int32 HealthBurst = 0;

	/** Multiplies how long the cryo cannon freezes this enemy (bosses resist). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float FreezeResistance = 1.0f;

	/** Optional per-type voice (otherwise the shared enemy sounds). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Sound")
	TObjectPtr<USoundBase> GrowlOverride;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Sound")
	TObjectPtr<USoundBase> AttackOverride;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Sound")
	TObjectPtr<USoundBase> DeathOverride;

	/** Blinks to the player's side every few seconds (Golge). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Special")
	bool bTeleporter = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Special")
	float TeleportInterval = 4.0f;

	/** Half see-through, flickering (Golge). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Special")
	bool bGhostly = false;

	/** Explode enemies also go off when killed (with this share of the damage). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Special")
	float DeathBlastShare = 0.6f;

	/** Encased in ice: no moving or attacking, and every hit does 50% more damage. */
	void Freeze(float Seconds);
	bool IsFrozen() const;

	/** Start chasing at once instead of waiting to see the player (arena waves). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	bool bStartAwake = false;

	bool IsDead() const { return bDead; }
	bool IsAwake() const { return bAwake; }
	/** Start hunting the player now (arena waves and stragglers). A summoner's first call counts from this moment. */
	void WakeUp();
	float GetHealthFraction() const { return MaxHealth > 0.0f ? FMath::Clamp(Health / MaxHealth, 0.0f, 1.0f) : 0.0f; }

	FCIEnemyEvent OnDied;

	virtual void Tick(float DeltaSeconds) override;
	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	/** Called just before an attack starts, so child classes can pick the attack (and its flipbook). */
	virtual void OnAttackChosen(APawn* Player) {}
	virtual void PerformAttack(APawn* Player);
	virtual void Die();

	/** Fires one enemy fireball. */
	class ACIProjectile* LaunchFireball(const FVector& From, const FVector& Direction, float Speed, float Damage, float Size = 36.0f, float SplashShare = 0.4f);
	FVector MuzzleLocation(const FVector& Target) const;
	FVector PlayerAimPoint(const APawn* Player) const;
	void ApplyHitbox();
	void Blast(float Damage);
	bool TryTeleportNear(const APawn* Player, float MinDist, float MaxDist);
	/** v0.10.2: a chaser that has not got anywhere for a while reappears out of sight on the player's nav mesh. */
	bool Regroup(const APawn* Player);
	void SummonHelpers();
	void PatternAttack(APawn* Player);
	void BurstShot();
	void DropLoot();

	enum class EState : uint8 { Chase, Attack, Pain, Dead };

	void SetState(EState NewState);
	void ShowFlipbook(UPaperFlipbook* Flipbook, bool bLoop);
	void FaceCamera();
	void UpdateSpritePlacement();
	void ChasePlayer(APawn* Player, float Distance, bool bCanSee);
	void PushPlayer(APawn* Player, float UpShare);
	bool CanSee(const APawn* Player) const;
	float FlipbookLength(const UPaperFlipbook* Flipbook, float Fallback) const;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> GrowlSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> AttackSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> PainSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> DeathSound;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> FireFrames;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> BurstFrames;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> IchorFrames;

	EState State = EState::Chase;
	float FrozenUntil = 0.0f;
	bool bFrozenVisual = false;
	float Health = 60.0f;

	/** The killing blow came from a player ability (chapter goals). */
	bool bLastHitByAbility = false;

	/** Damage multiplier for bullets that hit the head (top HeadShare of the hit box). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Combat")
	float HeadshotMultiplier = 2.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy|Combat")
	float HeadShare = 0.27f;

	bool IsHeadHit(const FVector& Point) const;
	float VisualHeight() const;
	float StateTime = 0.0f;
	float NextAttackTime = 0.0f;
	float NextRepath = 0.0f;
	bool bNoPath = false;   // last MoveToActor found no path
	float NextStuckCheck = 0.0f;
	float NextSummonTime = 0.0f;
	int32 PatternStep = 0;
	int32 BurstLeft = 0;
	FTimerHandle BurstTimer;
	TWeakObjectPtr<APawn> BurstTarget;
	TArray<TWeakObjectPtr<class ACIEnemy>> Summoned;
	FVector LastCheckLocation = FVector::ZeroVector;
	int32 StuckChecks = 0;
	float NextGrowl = 0.0f;
	float NextSightCheck = 0.0f;
	float BobTime = 0.0f;
	bool bAwake = false;
	bool bCachedSight = false;
	bool bAttackLanded = false;
	bool bDead = false;
	/** Set by bosses while charging: the normal chase steering stays off. */
	bool bSuppressChase = false;
	bool bBlasted = false;
	float NextTeleport = 0.0f;
};
