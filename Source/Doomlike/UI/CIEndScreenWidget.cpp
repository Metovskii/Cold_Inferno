#include "UI/CIEndScreenWidget.h"
#include "CIPlayerController.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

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
	Panel->SetBrushColor(CIColors::Panel());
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

	const FText Title = FText::FromString(bVictory ? TEXT("ZAFER!") : TEXT("ÖLDÜN"));
	const FText Sub = FText::FromString(bVictory
		? TEXT("Soğuk Kardinal yok edildi. Kale senin.")
		: TEXT("Buz cehennemi bir kurban daha aldı..."));
	AddCentered(MakeText(Title, 72, bVictory ? CIColors::Gold() : FLinearColor(0.95f, 0.15f, 0.15f)), 6.0f);
	AddCentered(MakeText(Sub, 22, CIColors::Ice(), false), 26.0f);

	const int32 Minutes = FMath::FloorToInt(Seconds / 60.0f);
	const int32 Secs = FMath::FloorToInt(Seconds) % 60;
	AddCentered(MakeText(FText::FromString(FString::Printf(TEXT("Süre  %02d:%02d"), Minutes, Secs)), 24, CIColors::Cyan(), false), 6.0f);
	AddCentered(MakeText(FText::FromString(FString::Printf(TEXT("Öldürülen düşman  %d"), Kills)), 24, CIColors::Cyan(), false), 6.0f);
	AddCentered(MakeText(FText::FromString(FString::Printf(TEXT("Ölüm  %d"), Deaths)), 24, CIColors::Cyan(), false), 30.0f);

	UButton* Restart = nullptr;
	UButton* MainMenu = nullptr;
	AddCentered(MakeButton(FText::FromString(bVictory ? TEXT("TEKRAR OYNA") : TEXT("TEKRAR BAŞLA")), Restart), 12.0f);
	AddCentered(MakeButton(FText::FromString(TEXT("ANA MENÜYE DÖN")), MainMenu), 0.0f);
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
