#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIProgress.h"
#include "CIChapterReviewWidget.generated.h"

class UVerticalBox;
class UImage;

/**
 * End-of-chapter review: this chapter's numbers, its three goals (stars), the slot's records and lifetime
 * totals, and newly earned achievements. "Devam" carries on to the next chapter.
 */
UCLASS()
class DOOMLIKE_API UCIChapterReviewWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	/** Set before AddToViewport. */
	FCIChapterStats Stats;
	int32 StarMask = 0;
	int32 PrevStars = 0;
	float PrevBest = 0.0f;
	bool bNewRecord = false;
	int32 NewAchievements = 0;

	UPROPERTY(Transient)
	TObjectPtr<UCISaveSlot> SaveSlot;

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UFUNCTION() void OnContinueClicked();
	UFUNCTION() void OnMainMenuClicked();

private:
	void AddRow(UVerticalBox* Box, const TCHAR* Label, const FString& Value, const FLinearColor& Color, float Width = 400.0f);
	UVerticalBox* AddColumn(class UHorizontalBox* Row, const TCHAR* Title, bool bGold);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UImage>> StarImages;

	UPROPERTY(Transient)
	TObjectPtr<class UWidget> Panel;

	float Time = 0.0f;
	int32 StarsShown = 0;
	bool bDone = false;
};
