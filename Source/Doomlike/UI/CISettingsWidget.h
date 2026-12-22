#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CISettingsWidget.generated.h"

class UButton;
class USlider;
class UTextBlock;
class UVerticalBox;
class UWidget;

/**
 * Settings screen with five tabs: GENEL (volumes, mouse, FOV), OYNANIS (comfort and accessibility), GORUNTU (resolution, window mode, quality, VSync),
 * TUSLAR (rebindable keys) and DIL (pick the language from a list).
 */
UCLASS()
class DOOMLIKE_API UCISettingsWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	/** Called after the screen closes itself with the back button or Esc. */
	FSimpleDelegate OnClosed;

	void Close();
	void ShowTab(int32 Tab);

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnPreviewMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseWheel(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

	UFUNCTION() void OnMasterChanged(float Value);
	UFUNCTION() void OnMusicChanged(float Value);
	UFUNCTION() void OnSfxChanged(float Value);
	UFUNCTION() void OnSensitivityChanged(float Value);
	UFUNCTION() void OnFovChanged(float Value);
	UFUNCTION() void OnShakeChanged(float Value);
	UFUNCTION() void OnBobChanged(float Value);
	UFUNCTION() void OnFlashChanged(float Value);
	UFUNCTION() void OnPadChanged(float Value);
	UFUNCTION() void OnInvertToggle();
	UFUNCTION() void OnHintsToggle();
	UFUNCTION() void OnCrosshairPrev() { StepCrosshair(-1); }
	UFUNCTION() void OnCrosshairNext() { StepCrosshair(1); }
	UFUNCTION() void OnTab4() { ShowTab(4); }
	UFUNCTION() void OnResolutionPrev() { StepResolution(-1); }
	UFUNCTION() void OnResolutionNext() { StepResolution(1); }
	UFUNCTION() void OnWindowModePrev() { StepWindowMode(-1); }
	UFUNCTION() void OnWindowModeNext() { StepWindowMode(1); }
	UFUNCTION() void OnQualityPrev() { StepQuality(-1); }
	UFUNCTION() void OnQualityNext() { StepQuality(1); }
	UFUNCTION() void OnVSyncToggle();
	UFUNCTION() void OnFpsToggle();
	UFUNCTION() void OnApplyClicked();
	UFUNCTION() void OnBackClicked();
	UFUNCTION() void OnDefaultKeysClicked();
	UFUNCTION() void OnTab0() { ShowTab(0); }
	UFUNCTION() void OnTab1() { ShowTab(1); }
	UFUNCTION() void OnTab2() { ShowTab(2); }
	UFUNCTION() void OnTab3() { ShowTab(3); }
	UFUNCTION() void OnLanguage0() { PickLanguage(0); }
	UFUNCTION() void OnLanguage1() { PickLanguage(1); }
	UFUNCTION() void OnLanguage2() { PickLanguage(2); }
	UFUNCTION() void OnLanguage3() { PickLanguage(3); }
	UFUNCTION() void OnKey0() { BeginRebind(0); }
	UFUNCTION() void OnKey1() { BeginRebind(1); }
	UFUNCTION() void OnKey2() { BeginRebind(2); }
	UFUNCTION() void OnKey3() { BeginRebind(3); }
	UFUNCTION() void OnKey4() { BeginRebind(4); }
	UFUNCTION() void OnKey5() { BeginRebind(5); }
	UFUNCTION() void OnKey6() { BeginRebind(6); }
	UFUNCTION() void OnKey7() { BeginRebind(7); }
	UFUNCTION() void OnKey8() { BeginRebind(8); }
	UFUNCTION() void OnKey9() { BeginRebind(9); }
	UFUNCTION() void OnKey10() { BeginRebind(10); }
	UFUNCTION() void OnKey11() { BeginRebind(11); }

private:
	UWidget* MakeLabel(const FText& Text, float Width, int32 Size, const FLinearColor& Color, bool bCenter = false, UTextBlock** OutText = nullptr);
	UVerticalBox* MakePage();
	void AddRow(UVerticalBox* Page, const FText& Label, UWidget* Control);
	USlider* AddSlider(UVerticalBox* Page, const FText& Label, float Min, float Max, float Value, TObjectPtr<UTextBlock>& OutValue);
	void AddCycle(UVerticalBox* Page, const FText& Label, const TCHAR* PrevFunction, const TCHAR* NextFunction, TObjectPtr<UTextBlock>& OutValue);
	void Bind(UButton* Button, const TCHAR* Function);

	void StepResolution(int32 Dir);
	void StepWindowMode(int32 Dir);
	void StepCrosshair(int32 Dir);
	void StepQuality(int32 Dir);
	void PickLanguage(int32 Language);
	void BeginRebind(int32 Index);
	void FinishRebind(const FKey& Key);
	void RefreshLabels();
	void RebuildAll();

	UPROPERTY(Transient) TObjectPtr<UTextBlock> MasterValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> MusicValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SfxValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SensitivityValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FovValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ShakeValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> BobValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FlashValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> PadValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> InvertValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> HintsValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> CrosshairValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ResolutionValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> WindowModeValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> QualityValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> VSyncValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FpsValue;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TArray<TObjectPtr<UTextBlock>> KeyTexts;
	UPROPERTY(Transient) TArray<TObjectPtr<UTextBlock>> TabTexts;
	UPROPERTY(Transient) TArray<TObjectPtr<UWidget>> Pages;
	UPROPERTY(Transient) TObjectPtr<UWidget> DefaultKeysButton;

	TArray<FIntPoint> Resolutions;
	int32 ResolutionIndex = 0;
	int32 WindowModeIndex = 0;
	int32 Quality = 2;
	bool bVSync = false;
	int32 CurrentTab = 0;
	int32 RebindIndex = -1;
	bool bLanguageChanged = false;
};
