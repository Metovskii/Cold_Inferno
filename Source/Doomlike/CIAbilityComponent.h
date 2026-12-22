#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/DamageType.h"
#include "CIAbilityComponent.generated.h"

class ACISpriteActor;

/** Damage dealt by the player's abilities. The Winter King's shield only breaks to this. */
UCLASS()
class DOOMLIKE_API UCIAbilityDamageType : public UDamageType
{
	GENERATED_BODY()
};

/**
 * The three boss rewards, each with a one-minute cooldown:
 * Q Buz Novasi (freeze + damage everything around, wipes enemy fireballs),
 * F Cig Hucumu (dash forward, untouchable, crushing what it passes),
 * R Buz Meteoru (an ice meteor falls where the player aims).
 */
UCLASS(ClassGroup = (ColdInferno), meta = (BlueprintSpawnableComponent))
class DOOMLIKE_API UCIAbilityComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCIAbilityComponent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float Cooldown = 60.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float NovaRadius = 1300.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float NovaDamage = 140.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float DashDamage = 260.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float MeteorDamage = 900.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Abilities")
	float MeteorRadius = 750.0f;

	/** Returns false (and tells the player why) when locked or cooling down. */
	bool TryUse(int32 Index);

	/** Seconds until the ability is ready again (0 = ready). */
	float GetRemaining(int32 Index) const;
	bool IsInvulnerable() const;

	/** Every ability is ready at once (start of the demo chapter). */
	static void ResetCooldowns() { for (double& T : ReadyAt) { T = 0.0; } }

	static FText AbilityName(int32 Index);
	/** The key the ability is bound to (settings), e.g. "Q". */
	static FString AbilityKey(int32 Index);
	static const TCHAR* AbilityIcon(int32 Index);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void BeginPlay() override;

private:
	void Nova();
	void Dash();
	void Meteor();
	void MeteorImpact(const FVector& At);
	void Say(const FText& Text) const;

	/** Ready times survive level loads, so a fresh level cannot be used to skip a cooldown. */
	static double ReadyAt[3];

	float DashUntil = 0.0f;
	float InvulnerableUntil = 0.0f;
	float NextTrail = 0.0f;
	FVector DashDir = FVector::ForwardVector;
	TSet<TWeakObjectPtr<AActor>> DashHit;
	bool bWasReady[3] = { true, true, true };

	struct FMeteor
	{
		TWeakObjectPtr<ACISpriteActor> Visual;
		FVector From;
		FVector To;
		float Start = 0.0f;
		float Duration = 0.7f;
	};
	TArray<FMeteor> Meteors;
};
