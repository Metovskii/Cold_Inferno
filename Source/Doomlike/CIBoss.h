#pragma once

#include "CoreMinimal.h"
#include "CIEnemy.h"
#include "CIBoss.generated.h"

/** Which boss this is: each has its own attack set. */
UENUM(BlueprintType)
enum class ECIBossKind : uint8
{
	/** Soguk Kardinal: volleys, rings, spirals, slam. */
	Cardinal,
	/** Kar Kolosu: thrown boulders, charges, earth-shaking slams. */
	Colossus,
	/** Golge Rahibe: blinks around, homing shadow orbs, dark waves. */
	Priestess,
	/** Kis Krali: everything, plus a shield that only abilities break. */
	WinterKing
};

/**
 * Soguk Kardinal: a floating boss that cycles through attack patterns
 * (aimed volley, ring of fireballs with a gap, spiral, ground slam) and calls in minions like a horde.
 * Below half health it enrages: faster, double rings, two-armed spiral, bigger summons.
 */
UCLASS(Blueprintable)
class DOOMLIKE_API ACIBoss : public ACIEnemy
{
	GENERATED_BODY()

public:
	ACIBoss();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	FText BossName = FText::FromString(TEXT("SO\u011EUK KARD\u0130NAL"));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	ECIBossKind Kind = ECIBossKind::Cardinal;

	/** FX frame prefix for this boss's shots (T_DarkOrb_ ...). Empty = enemy fireball. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	FString ShotFrames;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	FLinearColor ShotColor = FLinearColor(0.35f, 1.0f, 0.3f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float BoulderDamage = 30.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float ChargeDamage = 35.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float OrbDamage = 14.0f;

	/** Kis Krali: invulnerable to weapons until an ability hits; comes back ShieldDownTime seconds later. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Shield")
	bool bShieldPhases = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Shield")
	float ShieldDownTime = 22.0f;

	bool IsShielded() const { return bShield; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Flipbooks")
	TObjectPtr<UPaperFlipbook> RingFlipbook;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Flipbooks")
	TObjectPtr<UPaperFlipbook> SlamFlipbook;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Flipbooks")
	TObjectPtr<UPaperFlipbook> SummonFlipbook;

	/** Short enemy names (BP_Enemy_<Name>) the boss calls in. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	TArray<FString> MinionTypes = { TEXT("Kosucu"), TEXT("Kosucu"), TEXT("Kultist") };

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	int32 MinionsPerSummon = 4;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	int32 MaxMinions = 10;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss")
	float SummonInterval = 15.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float VolleyDamage = 12.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float RingDamage = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float SpiralDamage = 7.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float SlamDamage = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boss|Damage")
	float SlamRadius = 750.0f;

	bool IsEnraged() const { return bEnraged; }

	/** The boss the HUD shows a health bar for (awake and alive), if any. */
	static ACIBoss* GetActive();

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnAttackChosen(APawn* Player) override;
	virtual void PerformAttack(APawn* Player) override;
	virtual void Die() override;

private:
	enum class EPattern : uint8 { Volley, Ring, Spiral, Slam, Summon, Boulder, Charge, Homing, Teleport, DarkWave };

	void FireRing(APawn* Player, int32 Count, float AngleOffset, int32 GapSize, float Speed = 950.0f, float Damage = -1.0f);
	void ChoosePattern(APawn* Player, float Distance);
	void ThrowBoulders(APawn* Player, int32 Count);
	void StartCharge(APawn* Player);
	void LaunchOrbs(APawn* Player, int32 Count);
	void Blink(APawn* Player);
	void Volley(APawn* Player);
	void SetShield(bool bOn);
	class ACIProjectile* Shot(const FVector& From, const FVector& Dir, float Speed, float Damage, float Size, float Splash = 0.4f);
	void SpiralStep();
	void Summon(int32 Count);
	void Slam(APawn* Player);
	void Enrage();
	void Say(const FString& Text) const;
	int32 AliveMinions() const;

	UPROPERTY(Transient)
	TObjectPtr<UPaperFlipbook> CastFlipbook;

	UPROPERTY(Transient)
	TArray<TWeakObjectPtr<AActor>> Minions;

	static TWeakObjectPtr<ACIBoss> Active;

	EPattern Pattern = EPattern::Volley;
	int32 Step = 0;
	float NextSummon = 0.0f;
	float SpiralAngle = 0.0f;
	int32 SpiralShotsLeft = 0;
	bool bEnraged = false;
	bool bAnnounced = false;
	FTimerHandle SpiralTimer;
	FTimerHandle SecondRingTimer;
	TWeakObjectPtr<APawn> SpiralTarget;
	float ChargeUntil = 0.0f;
	FVector ChargeDir = FVector::ForwardVector;
	bool bChargeHit = false;
	bool bShield = false;
	float ShieldBackAt = 0.0f;
	float NextShieldHint = 0.0f;
	float NextShieldPing = 0.0f;
	FTimerHandle BlinkTimer;
};
