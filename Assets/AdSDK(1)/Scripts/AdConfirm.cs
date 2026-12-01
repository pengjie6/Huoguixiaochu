using System;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 激励广告弹窗（侧边栏「看广告领取奖励」按钮打开的就是这个面板）。
/// 两种打开方式都支持：
/// 1. 场景里放好的面板实例，按钮直接 SetActive(true) 打开；
/// 2. 代码调用 AdConfirm.Show(回调)，看完广告后执行自己的回调。
/// </summary>
public class AdConfirm : MonoBehaviour
{
    private static AdConfirm instance;

    [SerializeField] private Button btnClose;
    [SerializeField] private Button btnConfirm;

    [Tooltip("没有单独指定回调时，看完广告默认发放的金币数量")]
    [SerializeField] private int defaultRewardCoins = 100;

    private Action onCompleted;
    private bool isPlayingAd;

    public static void Show(Action callBack)
    {
        AdConfirm target = instance;

        // 场景里可能已经摆好一个关闭状态的面板，优先复用它，避免出现两份弹窗
        if (target == null)
        {
            AdConfirm[] found = FindObjectsOfType<AdConfirm>(true);
            if (found != null && found.Length > 0)
            {
                target = found[0];
            }
        }

        if (target == null)
        {
            // 场景里没有，就从 Resources 里实例化一份
            GameObject prefab = Resources.Load<GameObject>("AdConfirm");
            if (prefab == null)
            {
                Debug.LogError("AdConfirm 预制体未找到，请确保其位于 Resources 文件夹中。");
                return;
            }

            GameObject adConfirmInstance = Instantiate(prefab);
            target = adConfirmInstance.GetComponent<AdConfirm>();

            if (target == null)
            {
                Debug.LogError("AdConfirm 脚本未附加到预制体上，请检查预制体设置。");
                Destroy(adConfirmInstance);
                return;
            }
        }

        instance = target;
        target.onCompleted = callBack;
        target.gameObject.SetActive(true);
        target.transform.SetAsLastSibling();
    }

    private void Awake()
    {
        if (instance != null && instance != this)
        {
            Destroy(gameObject);
            return;
        }

        instance = this;
        // 注意：这里不要 SetActive(false)。
        // 面板在场景里本身就是关闭状态，如果用按钮 SetActive(true) 打开，
        // Awake 里再关掉会导致面板一闪就消失。
        if (btnClose != null)
        {
            btnClose.onClick.AddListener(OnClose);
        }
        if (btnConfirm != null)
        {
            btnConfirm.onClick.AddListener(OnConfirm);
        }
    }

    private void OnClose()
    {
        // 关闭后清空回调，避免下一次由按钮直接打开时误触发上一次的回调
        onCompleted = null;
        isPlayingAd = false;
        gameObject.SetActive(false);
    }

    private void OnConfirm()
    {
        if (isPlayingAd)
        {
            return;
        }

#if UNITY_EDITOR
        // 编辑器里没有广告，直接当作观看完成，方便调试奖励
        OnAdWatched();
#else
        if (AdManager.Instance == null)
        {
            Debug.LogError("[广告] 场景里没有 AdManager，无法播放广告");
            OnAdError("广告服务未初始化");
            return;
        }
        isPlayingAd = true;
        AdManager.Instance.ShowRewardedVideoAd(OnAdWatched, OnAdError);
#endif
    }

    private void OnAdWatched()
    {
        isPlayingAd = false;
        Debug.Log("广告观看完成");

        if (onCompleted != null)
        {
            Action callback = onCompleted;
            onCompleted = null;
            callback.Invoke();
        }
        else
        {
            GrantDefaultReward();
        }

        OnClose();
    }

    /// <summary>
    /// 直接由按钮打开面板时没有回调，这里发放默认金币奖励。
    /// </summary>
    private void GrantDefaultReward()
    {
        GameManager gameManager = GameManager.Instance;
        if (gameManager == null || gameManager.uiManager == null)
        {
            Debug.LogWarning("[广告] GameManager 尚未初始化，无法发放金币奖励");
            return;
        }

        gameManager.AddCoin(defaultRewardCoins);
        Debug.Log($"[广告] 激励视频完成，发放金币 {defaultRewardCoins}");
    }

    private void OnAdError(string errorMessage)
    {
        isPlayingAd = false;
        Debug.LogError($"广告播放失败: {errorMessage}");

        // 加载 AdError 预制体
        GameObject adErrorPrefab = Resources.Load<GameObject>("AdError");
        if (adErrorPrefab != null)
        {
            // 实例化 AdError
            GameObject adErrorInstance = Instantiate(adErrorPrefab, transform.position, Quaternion.identity);
            // 1 秒后销毁实例
            Destroy(adErrorInstance, 1.5f);
        }
        else
        {
            Debug.LogError("AdError 预制体未找到，请确保其位于 Resources 文件夹中。");
        }
    }
}
