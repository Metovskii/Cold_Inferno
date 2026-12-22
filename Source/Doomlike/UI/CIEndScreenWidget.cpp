#include "UI/CIEndScreenWidget.h"
#include "CILoc.h"
#include "CIPlayerController.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "Engine/Texture2D.h"

void UCIEndScreenWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCIEndScreenWidget::BuildWidget(UCanvasPanel* Root)
{
	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(bVictory ? FLinearColor(0.0f, 0.04f, 0.06f, 0.78f) : FLinearColor(0.08f, 0.0f, 0.02f, 0.78f));
	Fill(Root, Dim);

	UBorder* Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Panel->SetBrush(CIBrush::Box(TEXT("Frame"), 8.0f, CIColors::Panel()));
	Panel->SetPadding(FMargin(64.0f, 40.0f));
	Place(Root, Panel, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Panel->SetContent(Box);
	auto AddCentered = [Box](UWidget* Widget, float Bottom)
	{
		if (UVerticalBoxSlot* BoxSlot = Box->AddChildToVerticalBox(Widget))
		{
			BoxSlot->SetHorizontalAlignment(HAlign_Center);
			BoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	};

	const FText Title = FText::FromString(bVictory ? TEXT("ZAFER!") : TEXT("\u00D6LD\u00DCN"));
	const FText Sub = FText::FromString(bVictory
		? bShowcase ? TEXT("Yans\u0131ma par\u00E7aland\u0131. As\u0131l Kral taht\u0131nda bekliyor.") : TEXT("K\u0131\u015F Kral\u0131 d\u00FC\u015Ft\u00FC. Kale senin.")
		: TEXT("Buz cehennemi bir kurban daha ald\u0131..."));
	AddCentered(MakeText(Title, 72, bVictory ? CIColors::Gold() : FLinearColor(0.95f, 0.15f, 0.15f)), 6.0f);
	AddCentered(MakeText(Sub, 22, CIColors::Ice(), false), 26.0f);
	if (EndlessWave > 0)
	{
		AddCentered(MakeText(FText::FromString(CILoc::Printf(TEXT("DALGA %d"), EndlessWave)), 48, CIColors::Gold()), 4.0f);
		AddCentered(MakeText(FText::FromString(bEndlessRecord ? CILoc::Tr(TEXT("YEN\u0130 REKOR!")) : CILoc::Printf(TEXT("EN \u0130Y\u0130 %d"), UCIGameSettings::Get()->BestEndlessWave())),
			22, bEndlessRecord ? CIColors::Gold() : CIColors::Ice()), 18.0f);
	}

	const int32 Minutes = FMath::FloorToInt(Seconds / 60.0f);
	const int32 Secs = FMath::FloorToInt(Seconds) % 60;
	AddCentered(MakeText(FText::FromString(CILoc::Printf(TEXT("S\u00FCre  %02d:%02d"), Minutes, Secs)), 24, CIColors::Cyan(), false), 6.0f);
	AddCentered(MakeText(FText::FromString(CILoc::Printf(TEXT("\u00D6ld\u00FCr\u00FClen d\u00FC\u015Fman  %d"), Kills)), 24, CIColors::Cyan(), false), 6.0f);
	if (EndlessWave == 0)
	{
		AddCentered(MakeText(FText::FromString(CILoc::Printf(TEXT("\u00D6l\u00FCm  %d"), Deaths)), 24, CIColors::Cyan(), false), 6.0f);
		AddCentered(MakeText(FText::FromString(CILoc::Printf(TEXT("Gizli alan  %d / %d"), Secrets, SecretsTotal)), 24, CIColors::Cyan(), false), 6.0f);
	}
	AddCentered(MakeText(FText::Format(CILoc::T(TEXT("Zorluk  {0}")), UCIGameSettings::DifficultyName(Difficulty)), 24, CIColors::Cyan(), false), 18.0f);

	if (bVictory && bShowcase)
	{
		AddCentered(MakeText(FText::FromString(TEXT("TAM OYUN")), 30, CIColors::Gold()), 4.0f);
		AddCentered(MakeText(FText::FromString(TEXT("10 b\u00F6l\u00FCm  \u00B7  4 boss  \u00B7  sonsuz arena")), 22, CIColors::Ice(), false), 26.0f);
	}
	else if (bVictory)
	{
		// Three stars, each with what it was for.
		UHorizontalBox* Stars = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		struct FStarItem { bool bOn; const TCHAR* Label; };
		const FStarItem Items[] = {
			{ bStarSecrets, TEXT("T\u00FCm gizli alanlar") }, { bStarNoDeath, TEXT("Hi\u00E7 \u00F6lmeden") }, { bStarTime, TEXT("20 dk alt\u0131") } };
		for (const FStarItem& Item : Items)
		{
			UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
			UImage* Star = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
			if (UTexture2D* T = CIAssets::Texture(TEXT("UI"), Item.bOn ? TEXT("T_Star_On") : TEXT("T_Star_Off")))
			{
				Star->SetBrushFromTexture(T, false);
				Star->SetDesiredSizeOverride(FVector2D(64.0f, 64.0f));
			}
			if (UVerticalBoxSlot* S1 = Column->AddChildToVerticalBox(Star)) { S1->SetHorizontalAlignment(HAlign_Center); }
			if (UVerticalBoxSlot* S2 = Column->AddChildToVerticalBox(MakeText(FText::FromString(Item.Label), 16, Item.bOn ? CIColors::Gold() : CIColors::Dim(), false)))
			{
				S2->SetHorizontalAlignment(HAlign_Center);
			}
			if (UHorizontalBoxSlot* HS = Stars->AddChildToHorizontalBox(Column)) { HS->SetPadding(FMargin(18.0f, 0.0f)); }
		}
		AddCentered(Stars, 14.0f);
		const FString RankText = Rank == 1 ? FString(TEXT("YEN\u0130 REKOR!")) : Rank > 0 ? CILoc::Printf(TEXT("En iyi s\u00FCrelerde %d. s\u0131ra"), Rank) : FString(TEXT("En iyi 5'e giremedi"));
		AddCentered(MakeText(FText::FromString(RankText), 26, Rank == 1 ? CIColors::Gold() : CIColors::Ice()), 26.0f);
	}
	else
	{
		AddCentered(MakeText(FText::GetEmpty(), 8, CIColors::Dim(), false), 12.0f);
	}

	UButton* Restart = nullptr;
	UButton* MainMenu = nullptr;
	AddCentered(MakeButton(FText::FromString(bVictory ? TEXT("TEKRAR OYNA") : bCheckpoint ? TEXT("KONTROL NOKTASINDAN DEVAM") : TEXT("TEKRAR BA\u015ELA")), Restart), 12.0f);
	AddCentered(MakeButton(FText::FromString(TEXT("ANA MEN\u00DCYE D\u00D6N")), MainMenu), 0.0f);
	Restart->OnClicked.AddDynamic(this, &UCIEndScreenWidget::OnRestartClicked);
	MainMenu->OnClicked.AddDynamic(this, &UCIEndScreenWidget::OnMainMenuClicked);
}

void UCIEndScreenWidget::OnRestartClicked()
{
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		if (bVictory)
		{
			PC->RestartFromBeginning();
		}
		else
		{
			PC->RestartAfterDeath();
		}
	}
}

void UCIEndScreenWidget::OnMainMenuClicked()
{
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->GoToMainMenu();
	}
}
