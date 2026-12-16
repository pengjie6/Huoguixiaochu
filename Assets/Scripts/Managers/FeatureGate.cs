using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

/// <summary>
/// 上线功能闸门。
///
/// 独立文件，不修改任何原有脚本、预制体或场景资源：整个功能由下面这个
/// [RuntimeInitializeOnLoadMethod] 在场景加载后自动启动，删除本文件即可完全恢复原状。
///
/// 目前关闭的内容：
///   1. 集邮页（首页滑动列表里的集邮册 StampLayer）：整页内容隐藏，原地换成「敬请期待」；
///   2. 游戏内所有真实付费（充值）入口：
///      商店页与商店弹窗里的礼包/花币/体力套餐、去广告、恢复购买、通行证，
///      以及道具弹窗里的美元礼包和「更多花币」，全部隐藏；
///   3. 「评分 / 联系我们 / 恢复购买 / 使用条款 / 隐私政策」外链入口：点击只弹「敬请期待」。
///
/// 商店页保留的免费内容：看广告领芽币（StoreFreeGoldGift）。
/// 芽币（金币）用途：在游戏内购买道具——提示 / 洗牌 / 冻结，每个 400 芽币，
/// 也可以看激励视频免费获得道具和芽币。
/// </summary>
public class FeatureGate : MonoBehaviour
{
    /// <summary>统一提示文案。</summary>
    public const string ComingSoon = "敬请期待";

    private const string StampPlaceholderName = "ComingSoonPanel";

    private static FeatureGate instance;

    /// <summary>已经处理过的按钮实例，避免每帧重复改写。</summary>
    private readonly HashSet<int> gated = new HashSet<int>();

    private Text fontCarrier;
    private Font uiFont;
    private int frame;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    private static void Boot()
    {
        if (instance != null)
            return;

        GameObject host = new GameObject("[FeatureGate]");
        DontDestroyOnLoad(host);
        instance = host.AddComponent<FeatureGate>();
    }

    private void Start()
    {
        StartCoroutine(ApplyRoutine());
    }

    private void Update()
    {
        // 兜底：运行期才创建的按钮（弹窗、列表项）也要拦，低频扫描即可。
        frame++;
        if (frame % 60 == 0)
            GateButtons();
    }

    private IEnumerator ApplyRoutine()
    {
        // GameManager / HomeView 的初始化都在各自的 Start 里，等它们跑完再动手。
        // 这里刻意不用 GameManager.Instance：那个 getter 在实例为空时会临时新建一个
        // Controller，反而会把场景里真正的 GameManager 顶掉，只能用查找。
        GameManager gm = null;
        for (int i = 0; i < 300; i++)
        {
            gm = FindObjectOfType<GameManager>();
            if (gm != null)
                break;

            yield return null;
        }

        yield return null;

        CloseStampPage(gm);
        CloseStoreIAP(gm);
        GateButtons();
    }

    // ------------------------------------------------------------------
    // 一、集邮页整页替换成「敬请期待」
    // ------------------------------------------------------------------

    private void CloseStampPage(GameManager gm)
    {
        if (gm == null || gm.uiManager == null)
            return;

        StampLayer stamp = gm.uiManager.stampLayer;
        if (stamp == null)
            return;

        Transform root = stamp.transform;

        // 集邮册卡片、进度、解锁入口都挂在这些子节点下，直接整片关掉。
        for (int i = root.childCount - 1; i >= 0; i--)
            root.GetChild(i).gameObject.SetActive(false);

        BuildComingSoon(root, StampPlaceholderName, "集邮册正在准备中");
    }

    // ------------------------------------------------------------------
    // 二、隐藏商店里的所有真实付费（充值）入口，只保留看广告领芽币
    // ------------------------------------------------------------------

    private void CloseStoreIAP(GameManager gm)
    {
        if (gm == null || gm.uiManager == null)
            return;

        // 首页滑动列表里的商店页
        StoreLayer store = gm.uiManager.storeLayer;
        if (store != null)
        {
            HideGo(store.giftPackageViewRoot);   // 超值/超级/豪华礼包（美元）
            HideGo(store.coinPackageViewRoot);   // 花币套餐（美元）
            HideGo(store.lifePackageViewRoot);   // 无限体力套餐（美元）
            // 看广告领芽币卡片（StoreFreeGoldGift）保留不动
        }

        // 局内弹出的商店弹窗（快速补充）
        StoreView storeView = gm.uiManager.storeView;
        if (storeView != null)
        {
            HideGo(storeView.giftPackageViewRoot);
            HideGo(storeView.coinPackageViewRoot);
            HideGo(storeView.lifePackageViewRoot);
        }

        // 道具弹窗：美元礼包列表 + 「更多花币」（都是真实付费）
        BuyBoostView buyBoost = gm.uiManager.buyBoostView;
        if (buyBoost != null)
        {
            // 花币购买（GoldButton，400 芽币）和看广告免费领（AdButton）保留
        }

        // 去广告 / 恢复购买：两个商店里各有一套，全部隐藏（游戏不允许去广告）
        if (store != null)
        {
            HideByName(store.transform, "RemoveAds");
            HideByName(store.transform, "ResumePurchaseBtn");
        }
        if (storeView != null)
        {
            HideByName(storeView.transform, "RemoveAds");
            HideByName(storeView.transform, "ResumePurchaseBtn");
        }
        if (buyBoost != null)
        {
            HideByName(buyBoost.transform, "CostRoot");
            HideByName(buyBoost.transform, "GoldRoot");
        }
    }

    private static void HideGo(RectTransform root)
    {
        if (root != null)
            root.gameObject.SetActive(false);
    }

    /// <summary>在层级里按名字递归查找并隐藏所有同名子物体。</summary>
    private static void HideByName(Transform root, string childName)
    {
        if (root == null)
            return;

        for (int i = 0; i < root.childCount; i++)
        {
            Transform child = root.GetChild(i);
            if (child.name == childName)
                child.gameObject.SetActive(false);
            else
                HideByName(child, childName);
        }
    }

    private void BuildComingSoon(Transform parent, string placeholderName, string subtitleText)
    {
        if (parent.Find(placeholderName) != null)
            return;

        Font font = ResolveFont();

        GameObject panel = new GameObject(placeholderName, typeof(RectTransform));
        RectTransform prt = panel.GetComponent<RectTransform>();
        prt.SetParent(parent, false);
        prt.anchorMin = Vector2.zero;
        prt.anchorMax = Vector2.one;
        prt.offsetMin = Vector2.zero;
        prt.offsetMax = Vector2.zero;
        prt.localScale = Vector3.one;

        // 主标题：白字 + 玫瑰粗描边，任何背景上都看得清。
        CreateLabel(prt, "Title", ComingSoon, 96, new Vector2(0f, 80f), font,
            Color.white, new Color(0.80f, 0.33f, 0.42f, 1f), 4f);

        // 副标题：深棕字 + 白色描边，浅色花田背景上同样清楚。
        CreateLabel(prt, "Subtitle", subtitleText, 36, new Vector2(0f, -40f), font,
            new Color(0.36f, 0.22f, 0.20f, 1f), new Color(1f, 0.99f, 0.96f, 1f), 3f);
    }

    private static Text CreateLabel(Transform parent, string name, string content, int size,
        Vector2 anchoredPos, Font font, Color color, Color outlineColor, float outlineWidth)
    {
        GameObject go = new GameObject(name, typeof(RectTransform), typeof(Text));
        RectTransform rt = go.GetComponent<RectTransform>();
        rt.SetParent(parent, false);
        rt.anchorMin = new Vector2(0.5f, 0.5f);
        rt.anchorMax = new Vector2(0.5f, 0.5f);
        rt.pivot = new Vector2(0.5f, 0.5f);
        rt.anchoredPosition = anchoredPos;
        rt.sizeDelta = new Vector2(660f, size * 2.2f);
        rt.localScale = Vector3.one;

        Text text = go.GetComponent<Text>();
        text.font = font;
        text.text = content;
        text.fontSize = size;
        text.fontStyle = FontStyle.Bold;
        text.alignment = TextAnchor.MiddleCenter;
        text.color = color;
        text.horizontalOverflow = HorizontalWrapMode.Overflow;
        text.verticalOverflow = VerticalWrapMode.Overflow;
        text.supportRichText = false;
        text.raycastTarget = false;

        Outline outline = go.AddComponent<Outline>();
        outline.effectColor = outlineColor;
        outline.effectDistance = new Vector2(outlineWidth, -outlineWidth);
        outline.useGraphicAlpha = false;

        return text;
    }

    // ------------------------------------------------------------------
    // 二、按钮拦截：去广告 / 充值 / 外链类入口
    // ------------------------------------------------------------------

    private void GateButtons()
    {
        Button[] buttons = Resources.FindObjectsOfTypeAll<Button>();

        for (int i = 0; i < buttons.Length; i++)
        {
            Button button = buttons[i];
            if (button == null)
                continue;

            GameObject go = button.gameObject;

            // 过滤掉预制体资源里的按钮，只处理场景中的实例。
            if (!go.scene.IsValid())
                continue;

            int id = go.GetInstanceID();
            if (gated.Contains(id))
                continue;

            if (!NeedGate(button))
                continue;

            gated.Add(id);

            Text label = button.GetComponentInChildren<Text>(true);

            // 持久化监听（Inspector 里拖的）无法逐个移除，直接换一个全新的事件对象最干净。
            button.onClick = new Button.ButtonClickedEvent();
            button.onClick.AddListener(() => OnBlockedClick(label));
        }
    }

    private static bool NeedGate(Button button)
    {
        UnityEvent evt = button.onClick;
        int count = evt.GetPersistentEventCount();

        for (int i = 0; i < count; i++)
        {
            Object target = evt.GetPersistentTarget(i);
            string method = evt.GetPersistentMethodName(i);

            if (ShouldGate(target, method))
                return true;
        }

        return false;
    }

    private static bool ShouldGate(Object target, string method)
    {
        if (target == null || string.IsNullOrEmpty(method))
            return false;

        // 「花礼」入口不需要拦：它跳到的就是第 0 页商店，而那一页已经被整页替换成
        // 「敬请期待」，点进去看到的是提示页，比一闪而过的 Toast 更清楚。

        // 局内、商店页、设置页里的「去除广告」
        if (method == "RemoveAds" && (target is StoreLayer || target is StoreView || target is GameView))
            return true;

        // 道具弹窗里的真实支付（金额牌 / 更多花币）；用花币换道具、看视频领取都保留
        if (target is BuyBoostView && (method == "BuyIAP" || method == "MoreCoins"))
            return true;

        // 设置面板里的外链 / 恢复购买
        if (target is SettingView &&
            (method == "Rate" || method == "ContactUs" || method == "Restore" ||
             method == "Term" || method == "Policy"))
            return true;

        return false;
    }

    private void OnBlockedClick(Text label)
    {
        try
        {
            if (AudioManager.instance != null && AudioManager.instance.btnSound != null)
                AudioManager.instance.btnSound.Play();
        }
        catch
        {
            // 音频未初始化时忽略，不影响提示。
        }

        Text source = (label != null && label.font != null) ? label : FontCarrier();
        ToastUtil.Show(ComingSoon, source);
    }

    // ------------------------------------------------------------------
    // 字体
    // ------------------------------------------------------------------

    /// <summary>ToastUtil 需要一个 Text 作为字体来源，这里准备一个不显示的空壳。</summary>
    private Text FontCarrier()
    {
        if (fontCarrier == null)
        {
            GameObject go = new GameObject("FontCarrier", typeof(RectTransform), typeof(Text));
            go.transform.SetParent(transform, false);
            fontCarrier = go.GetComponent<Text>();
            fontCarrier.font = ResolveFont();
            fontCarrier.raycastTarget = false;
            go.SetActive(false);
        }

        return fontCarrier;
    }

    /// <summary>优先取界面里显示中文的 Text 的字体，保证「敬请期待」不缺字。</summary>
    private Font ResolveFont()
    {
        if (uiFont != null)
            return uiFont;

        Text[] all = Resources.FindObjectsOfTypeAll<Text>();

        for (int i = 0; i < all.Length; i++)
        {
            Text t = all[i];
            if (t == null || t.font == null || !t.gameObject.scene.IsValid())
                continue;

            if (HasChinese(t.text))
            {
                uiFont = t.font;
                return uiFont;
            }
        }

        for (int i = 0; i < all.Length; i++)
        {
            Text t = all[i];
            if (t == null || t.font == null || !t.gameObject.scene.IsValid())
                continue;

            uiFont = t.font;
            return uiFont;
        }

        try
        {
            uiFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }
        catch
        {
            // 极端情况下取不到，文字可能不显示，但不影响其它逻辑。
        }

        return uiFont;
    }

    private static bool HasChinese(string s)
    {
        if (string.IsNullOrEmpty(s))
            return false;

        for (int i = 0; i < s.Length; i++)
        {
            char c = s[i];
            if (c >= '\u4e00' && c <= '\u9fa5')
                return true;
        }

        return false;
    }
}
