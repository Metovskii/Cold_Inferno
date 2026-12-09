#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CIHealthComponent.generated.h"

class USoundBase;
class UDamageType;

DECLARE_MULTICAST_DELEGATE(FCIDeathEvent);

/** Player health and armour. Listens to the owner's AnyDamage event, so any ApplyDamage call hurts the player. */
UCLASS(ClassGroup = (ColdInferno), meta = (BlueprintSpawnableComponent))
class DOOMLIKE_API UCIHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCIHealthComponent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health")
	float Health = 100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health")
	float Armor = 0.0f;

	/** Share of incoming damage that armour soaks up while it lasts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health")
	float ArmorAbsorb = 0.5f;

	/** Returns true if anything was added (so pickups are not wasted at full health). */
	bool Heal(float Amount, float MaxHealth);
	bool AddArmor(float Amount, float MaxArmor);

	bool IsDead() const { return Health <= 0.0f; }
	float GetLastDamageTime() const { return LastDamageTime; }

	FCIDeathEvent OnDeath;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void HandleDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser);

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> HurtSound;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> DeathSound;

private:
	float LastDamageTime = -100.0f;
	float LastHurtSoundTime = -100.0f;
};
