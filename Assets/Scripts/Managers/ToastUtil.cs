using DG.Tweening;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 轻量提示条。不需要预制体，运行时自建一个独立 Canvas，显示一句话后自动淡出。
/// 用于「条件不满足」这类反馈：按钮点了有回应，但不打断玩家操作。
/// 字体沿用调用方传入的 Text 的字体，避免新增字体资源。
/// </summary>
public static class ToastUtil
{
    private static Canvas canvas;
    private static CanvasGroup group;
    private static Text label;
    private static Sequence tween;

    /// <param name="message">提示文案</param>
    /// <param name="fontSource">取它的字体来渲染（通常直接传界面上已有的 Text）</param>
    public static void Show(string message, Text fontSource)
    {
        if (string.IsNullOrEmpty(message))
            return;

        EnsureCreated(fontSource);

        if (fontSource != null && fontSource.font != null)
            label.font = fontSource.font;

        label.text = message;

        if (tween != null)
            tween.Kill();

        group.alpha = 0f;

        tween = DOTween.Sequence();
        tween.Append(group.DOFade(1f, 0.12f));
        tween.AppendInterval(1.5f);
        tween.Append(group.DOFade(0f, 0.25f));
        tween.SetUpdate(true); // 不受 Time.timeScale 影响
        tween.OnComplete(() =>
        {
            if (canvas != null)
                canvas.gameObject.SetActive(false);
        });
    }

    public static void Hide()
    {
        if (tween != null)
        {
            tween.Kill();
            tween = null;
        }
        if (canvas != null)
            canvas.gameObject.SetActive(false);
    }

    private static void EnsureCreated(Text fontSource)
    {
        if (canvas != null)
        {
            canvas.gameObject.SetActive(true);
            return;
        }

        GameObject root = new GameObject("ToastCanvas", typeof(Canvas), typeof(CanvasScaler));
        UnityEngine.Object.DontDestroyOnLoad(root);

        canvas = root.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 32000;

        CanvasScaler scaler = root.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(720f, 1280f);
        scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
        scaler.matchWidthOrHeight = 0f;

        group = root.AddComponent<CanvasGroup>();
        group.alpha = 0f;
        group.blocksRaycasts = false;
        group.interactable = false;

        GameObject panel = new GameObject("Panel", typeof(RectTransform), typeof(Image));
        panel.transform.SetParent(root.transform, false);
        RectTransform prt = panel.GetComponent<RectTransform>();
        prt.anchorMin = new Vector2(0.5f, 0f);
        prt.anchorMax = new Vector2(0.5f, 0f);
        prt.pivot = new Vector2(0.5f, 0f);
        prt.anchoredPosition = new Vector2(0f, 240f);
        prt.sizeDelta = new Vector2(600f, 88f);

        Image bg = panel.GetComponent<Image>();
        bg.color = new Color(0f, 0f, 0f, 0.75f);
        bg.raycastTarget = false;

        GameObject textGo = new GameObject("Label", typeof(RectTransform), typeof(Text));
        textGo.transform.SetParent(panel.transform, false);
        RectTransform trt = textGo.GetComponent<RectTransform>();
        trt.anchorMin = Vector2.zero;
        trt.anchorMax = Vector2.one;
        trt.offsetMin = new Vector2(18f, 8f);
        trt.offsetMax = new Vector2(-18f, -8f);

        label = textGo.GetComponent<Text>();
        label.alignment = TextAnchor.MiddleCenter;
        label.fontSize = 30;
        label.color = Color.white;
        label.fontStyle = FontStyle.Normal;
        label.horizontalOverflow = HorizontalWrapMode.Wrap;
        label.verticalOverflow = VerticalWrapMode.Truncate;
        label.supportRichText = false;
        label.raycastTarget = false;

        if (fontSource != null && fontSource.font != null)
        {
            label.font = fontSource.font;
        }
        else
        {
            // 兜底字体只用于极端情况，取不到也允许失败（文字会不显示，但不影响流程）。
            try
            {
                Font fallback = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                if (fallback != null)
                    label.font = fallback;
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("[Toast] 兜底字体获取失败: " + e.Message);
            }
        }
    }
}
