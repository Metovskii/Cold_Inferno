#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CICreditsWidget.generated.h"

class UVerticalBox;

/** Rolling credits over the menu scene. Any key or click closes them. */
UCLASS()
class DOOMLIKE_API UCICreditsWidget : public UCIWidgetBase
{
	GENERATED_BODY()

public:
	FSimpleDelegate OnClosed;

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

	void Close();

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> Roll;

	float Offset = 0.0f;
};
