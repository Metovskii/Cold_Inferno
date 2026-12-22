#include "UI/CIChapterReviewWidget.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CIRun.h"
#include "UI/CIMenuSceneWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"

void UCIChapterReviewWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCIChapterReviewWidget::AddRow(UVerticalBox* Box, const TCHAR* Label, const FString& Value, const FLinearColor& Color, float Width)
{
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UTextBlock* L = MakeText(FText::FromString(Label), 18, CIColors::Ice(), false);
	USizeBox* LBox = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	LBox->SetWidthOverride(Width * 0.6f);
	LBox->AddChild(L);
	Row->AddChildToHorizontalBox(LBox);
	UTextBlock* V = MakeText(FText::FromString(Value), 18, Color, true);
	V->SetJustification(ETextJustify::Right);
	USizeBox* VBox = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	VBox->SetWidthOverride(Width * 0.4f);
	VBox->AddChild(V);
	Row->AddChildToHorizontalBox(VBox);
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(Row))
	{
		S->SetPadding(FMargin(0.0f, 3.0f));
	}
}

UVerticalBox* UCIChapterReviewWidget::AddColumn(UHorizontalBox* Row, const TCHAR* Title, bool bGold)
{
	UBorder* Frame = MakeFrame(bGold, FMargin(26.0f, 18.0f));
	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Frame->SetContent(Box);
	if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(MakeText(FText::FromString(Title), 22, bGold ? CIColors::Gold() : CIColors::Cyan())))
	{
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 10.0f));
	}
	if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Frame))
	{
		S->SetPadding(FMargin(10.0f, 0.0f));
		S->SetVerticalAlignment(VAlign_Fill);
	}
	return Box;
}

void UCIChapterReviewWidget::BuildWidget(UCanvasPanel* Root)
{
	// The title screen's animated winter scene behind the review, a little darkened for reading.
	if (CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Sky")))
	{
		Fill(Root, WidgetTree->ConstructWidget<UCIMenuSceneWidget>(UCIMenuSceneWidget::StaticClass()));
	}
	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(FLinearColor(0.0f, 0.02f, 0.05f, CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Sky")) ? 0.38f : 0.82f));
	Fill(Root, Dim);

	UVerticalBox* Main = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Place(Root, Main, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	Panel = Main;
	auto Center = [Main](UWidget* W, float Bottom)
	{
		if (UVerticalBoxSlot* S = Main->AddChildToVerticalBox(W))
		{
			S->SetHorizontalAlignment(HAlign_Center);
			S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	};
	const int32 Chapter = Stats.Chapter;
	Center(MakeBanner(FText::FromString(TEXT("B\u00D6L\u00DCM TAMAMLANDI")), 34, true), 8.0f);
	Center(MakeText(FText::FromString(CILoc::Tr(FCIRun::ChapterName(Chapter))), 30, CIColors::Cyan()), 4.0f);
	Center(MakeText(UCIGameSettings::DifficultyName(SaveSlot ? SaveSlot->Difficulty : UCIGameSettings::Get()->Difficulty), 16, CIColors::Dim(), false), 16.0f);

	UHorizontalBox* Columns = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Center(Columns, 18.0f);

	// --- this chapter
	{
		UVerticalBox* Box = AddColumn(Columns, TEXT("BU B\u00D6L\u00DCM"), false);
		AddRow(Box, TEXT("S\u00FCre"), CIProgress::FormatTime(Stats.Seconds()), CIColors::Ice(), 340.0f);
		AddRow(Box, TEXT("Le\u015F"), FString::FromInt(Stats.Kills), CIColors::Ice(), 340.0f);
		AddRow(Box, TEXT("Yetenek le\u015Fi"), FString::FromInt(Stats.AbilityKills), CIColors::Ice(), 340.0f);
		AddRow(Box, TEXT("\u00D6l\u00FCm"), FString::FromInt(Stats.Deaths), Stats.Deaths == 0 ? CIColors::Gold() : CIColors::Ice(), 340.0f);
		AddRow(Box, TEXT("Gizli alan"), FString::Printf(TEXT("%d / %d"), Stats.SecretsFound, FMath::Max(Stats.SecretsTotal, 0)),
			Stats.SecretsTotal > 0 && Stats.SecretsFound >= Stats.SecretsTotal ? CIColors::Gold() : CIColors::Ice(), 340.0f);
		AddRow(Box, TEXT("Al\u0131nan hasar"), FString::FromInt(FMath::RoundToInt(Stats.DamageTaken)), CIColors::Ice(), 340.0f);
		Box->AddChildToVerticalBox(MakeDivider(300.0f));
		if (bNewRecord)
		{
			if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(MakeText(FText::FromString(TEXT("YEN\u0130 REKOR!")), 22, CIColors::Gold())))
			{
				S->SetHorizontalAlignment(HAlign_Center);
				S->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));
			}
			AddRow(Box, TEXT("Eski rekor"), CIProgress::FormatTime(PrevBest), CIColors::Dim(), 340.0f);
		}
		else if (SaveSlot)
		{
			const FCIChapterRecord* R = SaveSlot->FindRecord(Chapter);
			AddRow(Box, TEXT("En iyi s\u00FCre"), CIProgress::FormatTime(R ? R->BestSeconds : Stats.Seconds()), CIColors::Cyan(), 340.0f);
		}
	}

	// --- goals
	{
		UVerticalBox* Box = AddColumn(Columns, TEXT("G\u00D6REVLER"), true);
		for (int32 i = 0; i < 3; ++i)
		{
			const FCIMission& Mission = CIProgress::Mission(Chapter, i);
			const bool bOn = (StarMask & (1 << i)) != 0;
			UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
			UImage* Star = MakeIcon(TEXT("T_Star_Off"), 1.5f);
			if (Star)
			{
				StarImages.Add(Star);
				if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Star)) { S->SetVerticalAlignment(VAlign_Center); S->SetPadding(FMargin(0.0f, 0.0f, 12.0f, 0.0f)); }
			}
			UVerticalBox* Text = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
			UTextBlock* Line = MakeText(CIProgress::MissionText(Mission), 18, bOn ? CIColors::Gold() : CIColors::Ice(), true);
			USizeBox* LineBox = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
			LineBox->SetWidthOverride(380.0f);
			Line->SetAutoWrapText(true);
			LineBox->AddChild(Line);
			Text->AddChildToVerticalBox(LineBox);
			FString Progress = Stats.Progress(Mission);
			if (bOn && !(PrevStars & (1 << i)) && SaveSlot)
			{
				Progress += TEXT("   ") + CILoc::Tr(TEXT("YEN\u0130 YILDIZ!"));
			}
			Text->AddChildToVerticalBox(MakeText(FText::FromString(Progress), 15, bOn ? CIColors::Cyan() : CIColors::Dim(), false));
			if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Text)) { S->SetVerticalAlignment(VAlign_Center); }
			if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(Row)) { S->SetPadding(FMargin(0.0f, 8.0f)); }
		}
		if (SaveSlot)
		{
			const FCIChapterRecord* R = SaveSlot->FindRecord(Chapter);
			AddRow(Box, TEXT("Bu b\u00F6l\u00FCm\u00FCn y\u0131ld\u0131zlar\u0131"), FString::Printf(TEXT("%d / 3"), CIProgress::StarCount(R ? R->Stars : StarMask)), CIColors::Gold(), 440.0f);
		}
	}

	// --- save slot overall
	{
		UVerticalBox* Box = AddColumn(Columns, SaveSlot ? *CILoc::Printf(TEXT("KAYIT %d  \u00B7  GENEL"), SaveSlot->SlotIndex + 1) : TEXT("GENEL"), false);
		if (SaveSlot)
		{
			int32 Cleared = 0;
			for (int32 c = 1; c <= UCISaveSlot::NumChapters; ++c) { const FCIChapterRecord* R = SaveSlot->FindRecord(c); Cleared += R && R->Clears > 0 ? 1 : 0; }
			AddRow(Box, TEXT("Toplam s\u00FCre"), CIProgress::FormatTime(SaveSlot->PlaySeconds), CIColors::Ice(), 360.0f);
			AddRow(Box, TEXT("Toplam le\u015F"), FString::FromInt(SaveSlot->Kills), CIColors::Ice(), 360.0f);
			AddRow(Box, TEXT("\u00D6l\u00FCm"), FString::FromInt(SaveSlot->Deaths), CIColors::Ice(), 360.0f);
			AddRow(Box, TEXT("Gizli alan"), FString::FromInt(SaveSlot->Secrets), CIColors::Ice(), 360.0f);
			AddRow(Box, TEXT("Biten b\u00F6l\u00FCm"), FString::Printf(TEXT("%d / %d"), Cleared, UCISaveSlot::NumChapters), CIColors::Ice(), 360.0f);
			AddRow(Box, TEXT("Y\u0131ld\u0131zlar"), FString::Printf(TEXT("%d / %d"), SaveSlot->TotalStars(), UCISaveSlot::NumChapters * 3), CIColors::Gold(), 360.0f);
			AddRow(Box, TEXT("Ba\u015Far\u0131mlar"), FString::Printf(TEXT("%d / %d"), SaveSlot->AchievementCount(), UCISaveSlot::NumAchievements), CIColors::Gold(), 360.0f);
			for (int32 i = 0; i < UCISaveSlot::NumAchievements; ++i)
			{
				if (!(NewAchievements & (1 << i)))
				{
					continue;
				}
				UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
				if (UImage* Icon = MakeIcon(*FString::Printf(TEXT("T_Ach_%d"), i), 2.0f))
				{
					if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Icon)) { S->SetVerticalAlignment(VAlign_Center); S->SetPadding(FMargin(0.0f, 0.0f, 10.0f, 0.0f)); }
				}
				UVerticalBox* Text = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
				Text->AddChildToVerticalBox(MakeText(FText::FromString(CILoc::Tr(TEXT("YEN\u0130 BA\u015EARIM")) + TEXT(":  ") + CIProgress::AchievementName(i).ToString()), 16, CIColors::Gold()));
				Text->AddChildToVerticalBox(MakeText(CIProgress::AchievementDesc(i), 14, CIColors::Ice(), false));
				if (UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Text)) { S->SetVerticalAlignment(VAlign_Center); }
				if (UVerticalBoxSlot* S = Box->AddChildToVerticalBox(Row)) { S->SetPadding(FMargin(0.0f, 8.0f, 0.0f, 0.0f)); }
			}
		}
		else
		{
			UTextBlock* Note = MakeText(FText::FromString(FCIRun::bShowcase ? TEXT("Demo b\u00F6l\u00FCm\u00FC kay\u0131tlara i\u015Flenmez") : TEXT("Kay\u0131t yok: ilerleme kaydedilmiyor")), 16, CIColors::Dim(), false);
			Note->SetAutoWrapText(true);
			Box->AddChildToVerticalBox(Note);
		}
	}

	UHorizontalBox* Buttons = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UButton* Continue = nullptr;
	UButton* Menu = nullptr;
	if (UHorizontalBoxSlot* S = Buttons->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT("DEVAM ET")), Continue, 320.0f, 24))) { S->SetPadding(FMargin(12.0f, 0.0f)); }
	if (UHorizontalBoxSlot* S = Buttons->AddChildToHorizontalBox(MakeButton(FText::FromString(TEXT("ANA MEN\u00DC")), Menu, 320.0f, 24))) { S->SetPadding(FMargin(12.0f, 0.0f)); }
	Continue->OnClicked.AddDynamic(this, &UCIChapterReviewWidget::OnContinueClicked);
	Menu->OnClicked.AddDynamic(this, &UCIChapterReviewWidget::OnMainMenuClicked);
	Center(Buttons, 0.0f);
}

void UCIChapterReviewWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Time += InDeltaTime;  // ticks while the game is paused
	if (Panel)
	{
		const float In = FMath::Clamp(Time / 0.45f, 0.0f, 1.0f);
		Panel->SetRenderOpacity(In);
		Panel->SetRenderTranslation(FVector2D(0.0f, (1.0f - In) * (1.0f - In) * 40.0f));
	}
	// The earned stars light up one by one.
	UTexture2D* On = CIAssets::Texture(TEXT("UI"), TEXT("T_Star_On"));
	for (int32 i = 0; i < StarImages.Num(); ++i)
	{
		const float T = Time - (0.7f + 0.45f * i);
		const bool bOn = (StarMask & (1 << i)) != 0;
		if (T >= 0.0f && bOn && i >= StarsShown)
		{
			StarsShown = i + 1;
			if (On)
			{
				StarImages[i]->SetBrush(CIBrush::Image(On, 1.5f));
			}
			FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Secret_Found")), 0.8f, 1.0f + 0.12f * i);
		}
		const float Pop = bOn && T >= 0.0f ? 1.0f + 0.5f * FMath::Exp(-T * 6.0f) * FMath::Cos(T * 18.0f) : 1.0f;
		StarImages[i]->SetRenderScale(FVector2D(Pop, Pop));
	}
}

FReply UCIChapterReviewWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		OnContinueClicked();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UCIChapterReviewWidget::OnContinueClicked()
{
	if (bDone || Time < 0.6f)
	{
		return;
	}
	bDone = true;
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ContinueAfterReview();
	}
}

void UCIChapterReviewWidget::OnMainMenuClicked()
{
	if (bDone)
	{
		return;
	}
	bDone = true;
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->GoToMainMenu();
	}
}
