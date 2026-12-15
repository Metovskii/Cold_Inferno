#include "UI/CISlotsWidget.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIProgress.h"
#include "CIRun.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/Spacer.h"
#include "Components/TextBlock.h"
#include "Components/UniformGridPanel.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"

void UCISlotsWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCISlotsWidget::BuildWidget(UCanvasPanel* Root)
{
	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(FLinearColor(0.0f, 0.01f, 0.04f, 0.72f));
	Fill(Root, Dim);
	Content = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Place(Root, Content, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D(0.0f, 20.0f));
	ShowSlots();
}

FReply UCISlotsWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::Gamepad_FaceButton_Right)
	{
		OnBack();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UCISlotsWidget::Bind(UButton* Button, const TCHAR* Function)
{
	FScriptDelegate Delegate;
	Delegate.BindUFunction(this, FName(Function));
	Button->OnClicked.Add(Delegate);
}

namespace
{
	void AddCentered(UVerticalBox* Box, UWidget* Widget, float Bottom)
	{
		if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(Widget))
		{
			S->SetHorizontalAlignment(HAlign_Center);
			S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	}
}

UWidget* UCISlotsWidget::MakeSlotCard(int32 Index)
{
	const UCISaveSlot* Save = Slots[Index];
	UBorder* Frame = MakeFrame(Save->bUsed && Save->bFinished, FMargin(26.0f, 20.0f));
	USizeBox* Sized = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Sized->SetWidthOverride(420.0f);
	Sized->AddChild(Frame);
	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Frame->SetContent(Box);

	AddCentered(Box, MakeBanner(FText::FromString(CILoc::Printf(TEXT("KAYIT %d"), Index + 1)), 24, Save->bUsed && Save->bFinished), 12.0f);
	auto Row = [this, Box](const TCHAR* Label, const FString& Value, const FLinearColor& Color)
	{
		UHorizontalBox* H = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		if (UHorizontalBoxSlot* S = H->AddChildToHorizontalBox(MakeText(FText::FromString(Label), 17, CIColors::Ice(), false)))
		{
			S->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		}
		H->AddChildToHorizontalBox(MakeText(FText::FromString(Value), 17, Color, true));
		if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(H))
		{
			S->SetPadding(FMargin(8.0f, 3.0f));
		}
	};
	auto Button = [this, Box, Index](const TCHAR* Label, const TCHAR* Prefix, UTextBlock** OutLabel)
	{
		UButton* B = nullptr;
		USizeBox* Entry = MakeButton(FText::FromString(Label), B, 330.0f, 20);
		Bind(B, *FString::Printf(TEXT("%s%d"), Prefix, Index));
		if (OutLabel)
		{
			*OutLabel = ButtonText(B);
		}
		AddCentered(Box, Entry, 8.0f);
	};

	if (!Save->bUsed)
	{
		if (UImage* Icon = MakeIcon(TEXT("T_UI_SlotEmpty"), 3.0f, FLinearColor(0.6f, 0.8f, 1.0f, 0.8f)))
		{
			AddCentered(Box, Icon, 16.0f);
		}
		AddCentered(Box, MakeText(FText::FromString(TEXT("BO\u015E YUVA")), 26, CIColors::Dim()), 10.0f);
		AddCentered(Box, MakeText(FText::Format(CILoc::T(TEXT("ZORLUK: {0}")), UCIGameSettings::DifficultyName(UCIGameSettings::Get()->Difficulty)), 16, CIColors::Ice(), false), 4.0f);
		UTextBlock* Hint = MakeText(FText::FromString(TEXT("Zorluk ana men\u00FCden se\u00E7ilir ve kay\u0131tla birlikte saklan\u0131r.")), 14, CIColors::Dim(), false);
		Hint->SetAutoWrapText(true);
		Hint->SetJustification(ETextJustify::Center);
		AddCentered(Box, Hint, 30.0f);
		DeleteLabels.Add(nullptr);
		Button(TEXT("YEN\u0130 OYUN"), TEXT("OnPlay"), nullptr);
		return Sized;
	}

	const FText Where = Save->bFinished
		? CILoc::T(TEXT("OYUN TAMAMLANDI"))
		: FText::FromString(CILoc::Tr(FCIRun::ChapterName(Save->Chapter)));
	AddCentered(Box, MakeText(Where, 20, Save->bFinished ? CIColors::Gold() : CIColors::Cyan()), 2.0f);
	AddCentered(Box, MakeText(UCIGameSettings::DifficultyName(Save->Difficulty), 15, CIColors::Dim(), false), 8.0f);
	AddCentered(Box, MakeDivider(340.0f), 8.0f);
	int32 Cleared = 0;
	for (int32 c = 1; c <= UCISaveSlot::NumChapters; ++c) { const FCIChapterRecord* R = Save->FindRecord(c); Cleared += R && R->Clears > 0 ? 1 : 0; }
	Row(TEXT("S\u00FCre"), CIProgress::FormatTime(Save->PlaySeconds), CIColors::Ice());
	Row(TEXT("Biten b\u00F6l\u00FCm"), FString::Printf(TEXT("%d / %d"), Cleared, UCISaveSlot::NumChapters), CIColors::Ice());
	Row(TEXT("Y\u0131ld\u0131zlar"), FString::Printf(TEXT("%d / %d"), Save->TotalStars(), UCISaveSlot::NumChapters * 3), CIColors::Gold());
	Row(TEXT("Ba\u015Far\u0131mlar"), FString::Printf(TEXT("%d / %d"), Save->AchievementCount(), UCISaveSlot::NumAchievements), CIColors::Gold());
	Row(TEXT("Toplam le\u015F"), FString::FromInt(Save->Kills), CIColors::Ice());
	Row(TEXT("Son oyun"), Save->LastPlayed, CIColors::Dim());
	AddCentered(Box, MakeDivider(340.0f), 12.0f);
	Button(TEXT("DEVAM ET"), TEXT("OnPlay"), nullptr);
	Button(TEXT("B\u00D6L\u00DCMLER"), TEXT("OnChapters"), nullptr);
	Button(TEXT("BA\u015EARIMLAR"), TEXT("OnAchievements"), nullptr);
	UTextBlock* DeleteLabel = nullptr;
	Button(TEXT("S\u0130L"), TEXT("OnDelete"), &DeleteLabel);
	DeleteLabels.Add(DeleteLabel);
	return Sized;
}

void UCISlotsWidget::ShowSlots()
{
	Mode = 0;
	ConfirmDelete = -1;
	Content->ClearChildren();
	Slots.Reset();
	DeleteLabels.Reset();
	for (int32 i = 0; i < UCISaveSlot::NumSlots; ++i)
	{
		Slots.Add(UCISaveSlot::Load(i));
	}
	AddCentered(Content, MakeBanner(FText::FromString(TEXT("KAYIT YUVALARI")), 34), 20.0f);
	UHorizontalBox* Cards = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	for (int32 i = 0; i < UCISaveSlot::NumSlots; ++i)
	{
		if (UHorizontalBoxSlot* S = Cards->AddChildToHorizontalBox(MakeSlotCard(i)))
		{
			S->SetPadding(FMargin(12.0f, 0.0f));
		}
	}
	AddCentered(Content, Cards, 20.0f);
	UButton* Back = nullptr;
	AddCentered(Content, MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 260.0f, 22), 0.0f);
	Back->OnClicked.AddDynamic(this, &UCISlotsWidget::OnBack);
}

void UCISlotsWidget::ShowChapters(int32 InSlot)
{
	PlayClickSound();
	Mode = 1;
	CurrentSlot = InSlot;
	const UCISaveSlot* Save = Slots.IsValidIndex(InSlot) ? Slots[InSlot].Get() : nullptr;
	if (!Save)
	{
		return;
	}
	Content->ClearChildren();
	AddCentered(Content, MakeBanner(FText::FromString(CILoc::Printf(TEXT("KAYIT %d  \u00B7  B\u00D6L\u00DCMLER"), InSlot + 1)), 30), 6.0f);
	AddCentered(Content, MakeText(FText::FromString(TEXT("Kilitli b\u00F6l\u00FCmler, \u00F6ncekini bitirince a\u00E7\u0131l\u0131r.")), 16, CIColors::Dim(), false), 16.0f);

	UUniformGridPanel* Grid = WidgetTree->ConstructWidget<UUniformGridPanel>(UUniformGridPanel::StaticClass());
	Grid->SetSlotPadding(FMargin(8.0f, 6.0f));
	UTexture2D* StarOn = CIAssets::Texture(TEXT("UI"), TEXT("T_Star_On"));
	UTexture2D* StarOff = CIAssets::Texture(TEXT("UI"), TEXT("T_Star_Off"));
	UTexture2D* Lock = CIAssets::Texture(TEXT("UI"), TEXT("T_UI_Lock"));
	for (int32 c = 1; c <= UCISaveSlot::NumChapters; ++c)
	{
		const bool bOpen = c <= Save->Unlocked;
		const FCIChapterRecord* R = Save->FindRecord(c);
		UButton* B = nullptr;
		USizeBox* Entry = MakeButton(FText::GetEmpty(), B, 470.0f, 20);
		Entry->SetHeightOverride(78.0f);
		UVerticalBox* Inside = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		const bool bCurrent = c == Save->Chapter && !Save->bFinished;
		Inside->AddChildToVerticalBox(MakeText(FText::FromString(CILoc::Tr(FCIRun::ChapterName(c))), 20, !bOpen ? CIColors::Dim() : bCurrent ? CIColors::Gold() : CIColors::Ice()));
		UHorizontalBox* Line = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		if (bOpen)
		{
			for (int32 s = 0; s < 3; ++s)
			{
				UImage* Star = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
				Star->SetBrush(CIBrush::Image((R && (R->Stars & (1 << s))) ? StarOn : StarOff, 0.7f));
				if (UHorizontalBoxSlot* S = Line->AddChildToHorizontalBox(Star)) { S->SetPadding(FMargin(0.0f, 0.0f, 4.0f, 0.0f)); S->SetVerticalAlignment(VAlign_Center); }
			}
			const FString Best = R && R->Clears > 0 ? CILoc::Tr(TEXT("En iyi s\u00FCre")) + TEXT("  ") + CIProgress::FormatTime(R->BestSeconds) : CILoc::Tr(TEXT("Hen\u00FCz bitmedi"));
			if (UHorizontalBoxSlot* S = Line->AddChildToHorizontalBox(MakeText(FText::FromString(Best), 15, CIColors::Cyan(), false))) { S->SetPadding(FMargin(12.0f, 0.0f, 0.0f, 0.0f)); S->SetVerticalAlignment(VAlign_Center); }
		}
		else
		{
			if (Lock)
			{
				UImage* LockImage = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
				LockImage->SetBrush(CIBrush::Image(Lock, 1.5f));
				if (UHorizontalBoxSlot* S = Line->AddChildToHorizontalBox(LockImage)) { S->SetVerticalAlignment(VAlign_Center); S->SetPadding(FMargin(0.0f, 0.0f, 8.0f, 0.0f)); }
			}
			if (UHorizontalBoxSlot* S = Line->AddChildToHorizontalBox(MakeText(FText::FromString(TEXT("K\u0130L\u0130TL\u0130")), 15, CIColors::Dim(), false))) { S->SetVerticalAlignment(VAlign_Center); }
		}
		Inside->AddChildToVerticalBox(Line);
		B->SetContent(Inside);
		B->SetIsEnabled(bOpen);
		Bind(B, *FString::Printf(TEXT("OnChapter%d"), c));
		Grid->AddChildToUniformGrid(Entry, (c - 1) % 5, (c - 1) / 5);
	}
	AddCentered(Content, Grid, 18.0f);
	UButton* Back = nullptr;
	AddCentered(Content, MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 260.0f, 22), 0.0f);
	Back->OnClicked.AddDynamic(this, &UCISlotsWidget::OnBack);
}

void UCISlotsWidget::ShowAchievements(int32 InSlot)
{
	PlayClickSound();
	Mode = 2;
	CurrentSlot = InSlot;
	const UCISaveSlot* Save = Slots.IsValidIndex(InSlot) ? Slots[InSlot].Get() : nullptr;
	if (!Save)
	{
		return;
	}
	Content->ClearChildren();
	AddCentered(Content, MakeBanner(FText::FromString(CILoc::Printf(TEXT("BA\u015EARIMLAR  %d / %d"), Save->AchievementCount(), UCISaveSlot::NumAchievements)), 30, true), 18.0f);
	UUniformGridPanel* Grid = WidgetTree->ConstructWidget<UUniformGridPanel>(UUniformGridPanel::StaticClass());
	Grid->SetSlotPadding(FMargin(8.0f, 6.0f));
	for (int32 i = 0; i < UCISaveSlot::NumAchievements; ++i)
	{
		const bool bHave = Save->HasAchievement(i);
		UBorder* Tile = MakeFrame(bHave, FMargin(16.0f, 12.0f));
		USizeBox* Sized = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Sized->SetWidthOverride(345.0f);   // v0.10.2: 20 achievements in a 4 x 5 grid
		Sized->SetHeightOverride(88.0f);
		Sized->AddChild(Tile);
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Tile->SetContent(Row);
		if (UImage* Icon = MakeIcon(*FString::Printf(TEXT("T_Ach_%d"), i), 3.0f, bHave ? FLinearColor::White : FLinearColor(0.12f, 0.16f, 0.2f, 1.0f)))
		{
			if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Icon)) { S->SetVerticalAlignment(VAlign_Center); S->SetPadding(FMargin(0.0f, 0.0f, 14.0f, 0.0f)); }
		}
		UVerticalBox* Text = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Text->AddChildToVerticalBox(MakeText(CIProgress::AchievementName(i), 18, bHave ? CIColors::Gold() : CIColors::Dim()));
		UTextBlock* Desc = MakeText(CIProgress::AchievementDesc(i), 14, bHave ? CIColors::Ice() : CIColors::Dim(), false);
		Desc->SetAutoWrapText(true);
		Text->AddChildToVerticalBox(Desc);
		if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Text)) { S->SetVerticalAlignment(VAlign_Center); S->SetSize(FSlateChildSize(ESlateSizeRule::Fill)); }
		Grid->AddChildToUniformGrid(Sized, i / 4, i % 4);
	}
	AddCentered(Content, Grid, 18.0f);
	UButton* Back = nullptr;
	AddCentered(Content, MakeButton(FText::FromString(TEXT("GER\u0130")), Back, 260.0f, 22), 0.0f);
	Back->OnClicked.AddDynamic(this, &UCISlotsWidget::OnBack);
}

void UCISlotsWidget::OnBack()
{
	PlayBackSound();
	if (Mode != 0)
	{
		ShowSlots();
		return;
	}
	RemoveFromParent();
	OnClosed.ExecuteIfBound();
}

void UCISlotsWidget::PlaySlot(const UObject* WorldContext, int32 Index, int32 Chapter)
{
	UCISaveSlot* Save = UCISaveSlot::Load(Index);
	UCIGameSettings* Settings = UCIGameSettings::Get();
	if (!Save->bUsed)
	{
		Save = UCISaveSlot::Create(Index, Settings->Difficulty);
	}
	UCISaveSlot::SetActive(Save);
	Settings->Difficulty = Save->Difficulty;
	Settings->LastSlot = Index;
	Settings->Save();
	FCIRun::StartChapter(WorldContext, Chapter > 0 ? Chapter : Save->Chapter);
}

void UCISlotsWidget::PlayClicked(int32 Index)
{
	PlayClickSound();
	PlaySlot(this, Index, 0);
}

void UCISlotsWidget::ChapterClicked(int32 Chapter)
{
	PlayClickSound();
	PlaySlot(this, CurrentSlot, Chapter);
}

void UCISlotsWidget::DeleteClicked(int32 Index)
{
	if (ConfirmDelete != Index)
	{
		PlayClickSound();
		ConfirmDelete = Index;
		if (DeleteLabels.IsValidIndex(Index) && DeleteLabels[Index])
		{
			DeleteLabels[Index]->SetText(CILoc::T(TEXT("EM\u0130N M\u0130S\u0130N?")));
			DeleteLabels[Index]->SetColorAndOpacity(FSlateColor(FLinearColor(1.0f, 0.3f, 0.25f)));
		}
		return;
	}
	PlayBackSound();
	UCISaveSlot::Delete(Index);
	ShowSlots();
}
