#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CISlotsWidget.generated.h"

class UVerticalBox;
class UCISaveSlot;
class UTextBlock;

/**
 * Save slots screen (opened by "Yeni Oyun"): three slot cards (new / continue / chapters / achievements / delete),
 * the chapter list of a slot (locked chapters greyed out, stars and best times) and its achievements.
 */
UCLASS()
class DOOMLIKE_API UCISlotsWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	FSimpleDelegate OnClosed;

	/** Plays a slot from where it stopped (main menu "Devam et"). */
	static void PlaySlot(const UObject* WorldContext, int32 Index, int32 Chapter = 0);

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UFUNCTION() void OnPlay0() { PlayClicked(0); }
	UFUNCTION() void OnChapters0() { ShowChapters(0); }
	UFUNCTION() void OnAchievements0() { ShowAchievements(0); }
	UFUNCTION() void OnDelete0() { DeleteClicked(0); }
	UFUNCTION() void OnPlay1() { PlayClicked(1); }
	UFUNCTION() void OnChapters1() { ShowChapters(1); }
	UFUNCTION() void OnAchievements1() { ShowAchievements(1); }
	UFUNCTION() void OnDelete1() { DeleteClicked(1); }
	UFUNCTION() void OnPlay2() { PlayClicked(2); }
	UFUNCTION() void OnChapters2() { ShowChapters(2); }
	UFUNCTION() void OnAchievements2() { ShowAchievements(2); }
	UFUNCTION() void OnDelete2() { DeleteClicked(2); }
	UFUNCTION() void OnChapter1() { ChapterClicked(1); }
	UFUNCTION() void OnChapter2() { ChapterClicked(2); }
	UFUNCTION() void OnChapter3() { ChapterClicked(3); }
	UFUNCTION() void OnChapter4() { ChapterClicked(4); }
	UFUNCTION() void OnChapter5() { ChapterClicked(5); }
	UFUNCTION() void OnChapter6() { ChapterClicked(6); }
	UFUNCTION() void OnChapter7() { ChapterClicked(7); }
	UFUNCTION() void OnChapter8() { ChapterClicked(8); }
	UFUNCTION() void OnChapter9() { ChapterClicked(9); }
	UFUNCTION() void OnChapter10() { ChapterClicked(10); }
	UFUNCTION() void OnBack();

private:
	void ShowSlots();
	void ShowChapters(int32 Slot);
	void ShowAchievements(int32 Slot);
	void PlayClicked(int32 Slot);
	void DeleteClicked(int32 Slot);
	void ChapterClicked(int32 Chapter);
	void Bind(class UButton* Button, const TCHAR* Function);
	UWidget* MakeSlotCard(int32 Index);

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> Content;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UCISaveSlot>> Slots;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> DeleteLabels;

	int32 Mode = 0;           // 0 slots, 1 chapters, 2 achievements
	int32 CurrentSlot = 0;
	int32 ConfirmDelete = -1;
};
