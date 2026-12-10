#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "CIPlayerController.generated.h"

class UAudioComponent;
class UEnhancedInputComponent;
class UInputAction;
class UInputMappingContext;
class UCIHUDWidget;
class UCIPauseMenuWidget;
class ACIInteractable;
class UCIEndScreenWidget;

/**
 * Cold Inferno player controller. Set it as the Player Controller Class of BP_DoomlikeGameMode
 * (cold_inferno_setup.py does this). It leaves the existing player Blueprint untouched and adds:
 * weapons + health components, input (fire, 1-5, mouse wheel, Esc/P), HUD, pause menu,
 * enemy sounds and the user settings (mouse sensitivity, FOV, volume).
 */
UCLASS()
class DOOMLIKE_API ACIPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ACIPlayerController();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cold Inferno")
	FString MainMenuMap = TEXT("/Game/ColdInferno/Maps/MAP_MainMenu");

	void TogglePauseMenu();
	void ResumeGame();
	void GoToMainMenu();
	void QuitToDesktop();
	void ShowMessage(const FText& Message);
	/** Victory or death screen with restart / main menu buttons. */
	void ShowEndScreen(bool bVictory);
	/** Back to the last checkpoint (or the start) after dying. */
	void RestartAfterDeath();
	/** New run from the first arena. */
	void RestartFromBeginning();
	/** Counts a kill for the end screen. */
	static void NotifyKill() { ++RunKills; }
	void ApplyUserSettings();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void OnPossess(APawn* InPawn) override;
	virtual void PlayerTick(float DeltaTime) override;
	virtual void UpdateRotation(float DeltaTime) override;

private:
	void BuildInput();
	void AttachEnemyAudio(AActor* Actor);
	void OnActorSpawned(AActor* Actor);
	void OnPlayerDied();
	class UCIWeaponComponent* GetWeapons() const;

	void OnFireStarted();
	void OnFireStopped();
	void OnNextWeapon();
	void OnPrevWeapon();
	void OnPausePressed();
	void OnInteract();
	void OnJumpStarted();
	void OnJumpStopped();
	void UpdateFocus();
	void OnSlot1();
	void OnSlot2();
	void OnSlot3();
	void OnSlot4();
	void OnSlot5();
	void SelectSlot(int32 Index);

	UPROPERTY(Transient)
	TObjectPtr<UEnhancedInputComponent> CIInput;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> InputContext;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> FireAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> NextAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> PrevAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> PauseAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> InteractAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(Transient)
	TObjectPtr<UCIEndScreenWidget> EndScreen;

	/** Run statistics; they survive the level reload after a death. */
	static int32 RunKills;
	static int32 RunDeaths;
	static double RunStartTime;
	static bool bDeathReload;

	TWeakObjectPtr<ACIInteractable> Focused;
	float NextFocusCheck = 0.0f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInputAction>> SlotActions;

	UPROPERTY(Transient)
	TObjectPtr<UCIHUDWidget> HUDWidget;

	UPROPERTY(Transient)
	TObjectPtr<UCIPauseMenuWidget> PauseWidget;

	FDelegateHandle SpawnHandle;
	FTimerHandle RestartTimer;
	bool bDead = false;
};
