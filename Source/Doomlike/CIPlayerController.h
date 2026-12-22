#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "CIPickup.h"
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

	/** After a teleport: the fall guard must not pull the player back to where they were. */
	void ForgetSafeSpot() { bHasSafeSpot = false; NextSafeSpotTime = 0.0f; }
	/** Victory or death screen with restart / main menu buttons. */
	void ShowEndScreen(bool bVictory);
	/** Back to the last checkpoint (or the start) after dying. */
	void RestartAfterDeath();
	/** New run from the first arena. */
	void RestartFromBeginning();
	/** Hint panel text of a signpost trigger; <7> stands for the name of the key bound to action 7. */
	void ShowSign(const FString& Text);
	/** Counts a kill for the end screen. */
	static void NotifyKill(bool bByAbility = false, bool bBoss = false);
	/** v0.10.2: earns achievements the moment their counter is reached (kills, headshots...) and pays the reward. */
	static void CheckLiveAchievements(const UObject* WorldContext);
	/** Reward of one achievement: +25 health and armour (up to 200) and a quarter of every owned weapon's ammo. */
	void GrantAchievementReward(int32 Index, bool bAnnounce);

	// --- keys (red / blue doors in the tower)
	bool GiveKey(ECIKey Key);
	bool HasKey(ECIKey Key) const { return Key == ECIKey::None || (Key == ECIKey::Red && bRedKey) || (Key == ECIKey::Blue && bBlueKey); }

	// --- secrets
	void FoundSecret(FName Id, int32 Chapter = 0);
	static bool IsSecretFound(const UObject* WorldContext, FName Id);
	/** Secret id that is unique across the campaign's levels. */
	static FName SecretKey(const UObject* WorldContext, FName Id);

	// --- feedback
	/** Camera shake, 0..~1.5. */
	void AddShake(float Amount);
	/** Shakes the local player's camera if they are within Radius of Location (falls off with distance). */
	static void ShakeAt(const UObject* WorldContext, const FVector& Location, float Strength, float Radius);
	/** Hit marker (and kill sound) for the player's shots. */
	static void ConfirmHit(const UObject* WorldContext, bool bKill);
	/** A bullet hit an enemy's head: golden hit marker and a sharper click. */
	static void NotifyHeadshot(const UObject* WorldContext);
	/** Red edge flash pointing at whatever hurt the player. */
	void OnPlayerDamaged(const FVector& FromLocation, float Amount);
	void ApplyUserSettings();

	/**
	 * A chapter-ending portal was entered: records the chapter in the save slot, shows the review screen and runs
	 * Then when the player continues. bLeavesLevel: Then opens another level (or ends the game).
	 */
	void CompleteChapter(bool bLeavesLevel, TFunction<void()> Then);
	void ContinueAfterReview();

	/** Console cheat for testing later levels: unlocks all three abilities. */
	UFUNCTION(Exec)
	void CIAllAbilities();

	/** Console: removes a leaderboard entry (1-based rank), e.g. one made by a test run. */
	UFUNCTION(Exec)
	void CIDropScore(int32 Rank);

	/** Test / screenshots: all weapons with full ammo, then holds the given weapon. */
	UFUNCTION(Exec)
	void CIArm(int32 Weapon);

	/** Test / screenshots: 1 holds the trigger, 0 lets go. */
	UFUNCTION(Exec)
	void CIFire(int32 bOn);

	/** Test / screenshots: spawns BP_Enemy_<Name> Dist units ahead, Angle degrees off the view direction. */
	UFUNCTION(Exec)
	void CISpawn(const FString& Name, float Dist, float Angle);

	/** An arena was cleared: remember it, the player's kit and place. False when nothing was stored (endless arena). */
	bool TakeCheckpoint(class ACIArenaDirector* Cleared);

	/** Writes what the game window shows to a JPEG (trailer recorder, screen tour). */
	static bool SaveWindowShot(const FString& Path);
	/** Started with -CITour: opens every screen in turn and saves pictures to Saved/Tour. */
	static bool IsTour();
	/** Name after -CITest= : "endless" or "checkpoint" plays that feature by itself and logs CITEST lines. Empty = normal game. */
	static const FString& SelfTest();

	virtual void TickActor(float DeltaTime, enum ELevelTick TickType, FActorTickFunction& ThisTickFunction) override;

	/** True when started with -CIDemo (trailer recorder). */
	static bool IsDemoMode();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void OnPossess(APawn* InPawn) override;
	virtual void PlayerTick(float DeltaTime) override;
	void LimitLightDistance();
	/** Trailer recorder (-CIDemo): scripted fights in every map, frames to Saved/Demo. See CIDemo.cpp. */
	void TickDemo(float DeltaTime);
	void CaptureDemoFrame();
	float DemoTime = 0.0f;
	float DemoYaw = 0.0f;
	bool bDemoSetup = false;
	bool bDemoFiring = false;
	bool bDemoAbility = false;
	void GuardAgainstFalling();
	void RestoreCheckpoint();
	/** Fades between the three music stems: walking, fighting, boss. */
	void UpdateMusic(float DeltaTime);
	/** Shows each control hint once, when it first matters. */
	void UpdateHints();
	void RegenerateShowcaseAmmo();
	void BuildNavigation();
	/** Plays the demo chapter from the first arena to the end screen (-CITest=showcase). */
	void TickShowcaseTest();
	/** -CITest=view -CIViews="x,y,z,pitch,yaw,seconds[,arena];...": pictures of the level from given places, in Saved/View. */
	void TickViewTest();
	float NextAmmoRegen = 0.0f;
	void TickTour();
	void TickSelfTest();
	int32 TourStep = 0;
	double TourNext = 0.0;
	int32 MusicMood = 0;
	float NextMoodCheck = 0.0f;
	float StemVolume[3] = { 0.0f, 0.0f, 0.0f };
	float NextHintTime = 6.0f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<class UAudioComponent>> Stems;
	FVector LastSafeSpot = FVector::ZeroVector;
	bool bHasSafeSpot = false;
	float NextSafeSpotTime = 0.0f;
	virtual void UpdateRotation(float DeltaTime) override;

private:
	void BuildInput();
	/** (Re)maps every action to the keys in the settings (also the legacy walk / look axes). */
	void MapKeys();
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
	void OnAbility1();
	void OnAbility2();
	void OnAbility3();
	void UseAbility(int32 Index);
	void ApplyCarriedState();
	/** Counts the current chapter's secrets in this level (once per chapter). */
	void CountChapterSecrets();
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
	TArray<TObjectPtr<UInputAction>> AbilityActions;

	UPROPERTY(Transient)
	TObjectPtr<UCIEndScreenWidget> EndScreen;

	UPROPERTY(Transient)
	TObjectPtr<class UCIChapterReviewWidget> ReviewWidget;

	TFunction<void()> AfterReview;
	bool bReviewLeavesLevel = false;

	/** Run statistics; they survive the level reload after a death. */
	static int32 RunKills;
	static int32 RunDeaths;
	static double RunStartTime;
	static bool bDeathReload;
	static TSet<FName> FoundSecrets;

	bool bRedKey = false;
	bool bBlueKey = false;
	int32 SecretsTotal = 0;
	float ShakeAmount = 0.0f;
	float ShakeTime = 0.0f;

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
