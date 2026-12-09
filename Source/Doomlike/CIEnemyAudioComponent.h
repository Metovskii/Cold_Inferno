#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CIEnemyAudioComponent.generated.h"

class USoundBase;
class UDamageType;
class UPaperFlipbookComponent;

/**
 * Gives existing enemy Blueprints a voice without editing them: growls when the player is near,
 * a pain sound on damage, and a death sound when the enemy switches to a death flipbook or is destroyed.
 * ACIPlayerController attaches it at runtime to every actor whose class name contains "Enemy".
 */
UCLASS(ClassGroup = (ColdInferno), meta = (BlueprintSpawnableComponent))
class DOOMLIKE_API UCIEnemyAudioComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCIEnemyAudioComponent();

	/** The project's original enemy Blueprints only chase; this lets them hurt the player on contact. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float MeleeDamage = 10.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float MeleeRange = 140.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Enemy")
	float MeleeCooldown = 1.1f;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION()
	void HandleDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser);

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> GrowlSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> PainSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> DeathSound;

	UPROPERTY(Transient)
	TObjectPtr<UPaperFlipbookComponent> Flipbook;

private:
	void PlayDeath();

	bool bDead = false;
	float NextGrowl = 0.0f;
	float LastPain = -100.0f;
	float NextBite = 0.0f;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> AttackSound;
};
