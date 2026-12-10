#pragma once

#include "CoreMinimal.h"
#include "CIEnemy.h"
#include "CIBoss.generated.h"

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
	enum class EPattern : uint8 { Volley, Ring, Spiral, Slam, Summon };

	void FireRing(APawn* Player, int32 Count, float AngleOffset, int32 GapSize);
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
};
