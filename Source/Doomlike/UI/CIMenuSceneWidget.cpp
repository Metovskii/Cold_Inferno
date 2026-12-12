#include "UI/CIMenuSceneWidget.h"
#include "CIAssets.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"

void UCIMenuSceneWidget::BuildWidget(UCanvasPanel* Root)
{
	auto AddLayer = [this, Root](const TCHAR* Name, float Parallax, float Drift) -> UImage*
	{
		UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), Name);
		if (!Tex)
		{
			return nullptr;
		}
		UImage* Image = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
		Image->SetBrushFromTexture(Tex, false);
		Image->SetVisibility(ESlateVisibility::HitTestInvisible);
		UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Image);
		LayerSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		const float Pad = 60.0f * Parallax;
		LayerSlot->SetOffsets(FMargin(-Pad, -Pad, -Pad, -Pad));
		Layers.Add({ Image, Parallax, Drift });
		return Image;
	};
	AddLayer(TEXT("T_Menu_Sky"), 0.05f, 0.0f);
	AuroraLayer = AddLayer(TEXT("T_Menu_Aurora"), 0.1f, 0.0f);
	if (UTexture2D* StarTex = CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Star")))
	{
		for (int32 i = 0; i < 70; ++i)
		{
			UImage* Star = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
			Star->SetBrushFromTexture(StarTex, false);
			Star->SetVisibility(ESlateVisibility::HitTestInvisible);
			UCanvasPanelSlot* StarSlot = Root->AddChildToCanvas(Star);
			StarSlot->SetAnchors(FAnchors(FMath::FRand(), FMath::FRandRange(0.0f, 0.5f)));
			StarSlot->SetAlignment(FVector2D(0.5f, 0.5f));
			StarSlot->SetAutoSize(false);
			const float Size = FMath::RandRange(1, 3) * 4.0f;
			StarSlot->SetSize(FVector2D(Size, Size));
			Stars.Add(Star);
		}
	}
	MoonImage = AddLayer(TEXT("T_Menu_Moon"), 0.12f, 0.0f);
	AddLayer(TEXT("T_Menu_Mountains"), 0.25f, 0.0f);
	AddLayer(TEXT("T_Menu_Castle"), 0.45f, 0.0f);
	WindowsLayer = AddLayer(TEXT("T_Menu_Windows"), 0.45f, 0.0f);
	AddLayer(TEXT("T_Menu_Fog"), 0.6f, 18.0f);
	AddLayer(TEXT("T_Menu_Fore"), 0.9f, 0.0f);
	if (UTexture2D* FlakeTex = CIAssets::Texture(TEXT("UI"), TEXT("T_Menu_Flake")))
	{
		for (int32 i = 0; i < 110; ++i)
		{
			UImage* Flake = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
			Flake->SetBrushFromTexture(FlakeTex, false);
			Flake->SetVisibility(ESlateVisibility::HitTestInvisible);
			UCanvasPanelSlot* FlakeSlot = Root->AddChildToCanvas(Flake);
			FlakeSlot->SetAnchors(FAnchors(0.0f, 0.0f));
			FlakeSlot->SetAutoSize(false);
			const float Size = FMath::RandRange(1, 3) * 4.0f;
			FlakeSlot->SetSize(FVector2D(Size, Size));
			Flakes.Add(Flake);
			FlakeState.Add(FVector4(FMath::FRand(), FMath::FRand(), FMath::FRandRange(0.04f, 0.12f) * (Size / 8.0f + 0.5f), FMath::FRandRange(0.0f, 6.28f)));
		}
	}
	AddLayer(TEXT("T_Menu_Vignette"), 0.0f, 0.0f);
	SetVisibility(ESlateVisibility::HitTestInvisible);
}

void UCIMenuSceneWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Time += InDeltaTime;
	const FVector2D Size = MyGeometry.GetLocalSize();
	if (Size.X < 1.0f)
	{
		return;
	}
	FVector2D Mouse = FVector2D::ZeroVector;
	if (FSlateApplication::IsInitialized())
	{
		const FVector2D Local = MyGeometry.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos());
		Mouse = FVector2D(FMath::Clamp(Local.X / Size.X, 0.0f, 1.0f) - 0.5f, FMath::Clamp(Local.Y / Size.Y, 0.0f, 1.0f) - 0.5f);
	}
	Smoothed = FMath::Vector2DInterpTo(Smoothed, Mouse, InDeltaTime, 2.5f);
	for (const FLayer& L : Layers)
	{
		if (L.Image)
		{
			const float DriftX = L.Drift != 0.0f ? FMath::Sin(Time * 0.05f * L.Drift) * 40.0f : 0.0f;
			L.Image->SetRenderTranslation(FVector2D(-Smoothed.X * 90.0f * L.Parallax + DriftX, -Smoothed.Y * 50.0f * L.Parallax));
		}
	}
	if (AuroraLayer)
	{
		AuroraLayer->SetRenderOpacity(0.55f + 0.35f * FMath::Sin(Time * 0.4f) * FMath::Sin(Time * 0.23f + 1.0f));
	}
	if (MoonImage)
	{
		const float Glow = 0.9f + 0.1f * FMath::Sin(Time * 0.8f);
		MoonImage->SetColorAndOpacity(FLinearColor(Glow, Glow, 1.0f, 1.0f));
	}
	if (WindowsLayer)
	{
		const float F = 0.75f + 0.15f * FMath::Sin(Time * 9.0f) + 0.1f * FMath::Sin(Time * 23.0f + 2.0f) - (FMath::Frac(Time * 0.37f) < 0.05f ? 0.35f : 0.0f);
		WindowsLayer->SetRenderOpacity(FMath::Clamp(F, 0.2f, 1.0f));
	}
	for (int32 i = 0; i < Stars.Num(); ++i)
	{
		Stars[i]->SetRenderOpacity(0.35f + 0.65f * FMath::Abs(FMath::Sin(Time * (0.6f + (i % 7) * 0.27f) + i * 1.7f)));
		Stars[i]->SetRenderTranslation(-Smoothed * FVector2D(9.0f, 5.0f));
	}
	for (int32 i = 0; i < Flakes.Num(); ++i)
	{
		FVector4& F = FlakeState[i];
		F.Y += F.Z * InDeltaTime;
		F.X += (0.012f + 0.01f * FMath::Sin(Time * 0.7f + F.W)) * InDeltaTime;
		if (F.Y > 1.05f) { F.Y -= 1.1f; F.X = FMath::FRand(); }
		if (F.X > 1.02f) { F.X -= 1.04f; }
		const float Sway = FMath::Sin(Time * 1.6f + F.W) * 10.0f;
		if (UCanvasPanelSlot* FlakeSlot = Cast<UCanvasPanelSlot>(Flakes[i]->Slot))
		{
			FlakeSlot->SetPosition(FVector2D(F.X * Size.X + Sway - Smoothed.X * 70.0f, F.Y * Size.Y));
		}
	}
}
