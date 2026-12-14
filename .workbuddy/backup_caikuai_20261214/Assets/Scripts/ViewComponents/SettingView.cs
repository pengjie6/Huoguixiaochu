using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
  //电子邮件puhalskijsemen@gmail.com
//源码网站 开vpn全局模式打开 http://web3incubators.com/
//电报https://t.me/gamecode999
//网页客服 http://web3incubators.com/kefu.html
public class SettingView : BaseView
{
    public GameObject musicOn, musicOff;

    public GameObject soundOn, soundOff;

    public GameObject vibrationOn, vibrationOff;

    public string androidGameUrl;

    public string iosGameUrl;

    public string termUrl;

    public string privacyUrl;

    public string contactUrl;

    [Header("看广告领花币")]
    [Tooltip("看完激励视频发放的花币数量")]
    public int watchAdsCoinAmount = 100;

    public override void InitView()
    {
        if (AudioManager.instance.musicState == 0)
        {
            musicOn.SetActive(false);
            musicOff.SetActive(true);
        }
        else
        {
            musicOn.SetActive(true);
            musicOff.SetActive(false);
        }

        if (AudioManager.instance.soundState == 0)
        {
            soundOn.SetActive(false);
            soundOff.SetActive(true);
        }
        else
        {
            soundOn.SetActive(true);
            soundOff.SetActive(false);
        }

        if (AudioManager.instance.hapticState == 0)
        {
            vibrationOn.SetActive(false);
            vibrationOff.SetActive(true);
        }
        else
        {
            vibrationOn.SetActive(true);
            vibrationOff.SetActive(false);
        }
    }

    public override void Start()
    {

    }

    public override void Update()
    {

    }

    public override void ShowView()
    {
        base.ShowView();
        InitView();

        // 打开设置界面时弹出一次插屏广告（已购买去广告的玩家由 AdManager 内部跳过）
        if (AdManager.Instance != null)
            AdManager.Instance.ShowInterstitialAd();
    }

    public override void HideView()
    {
        base.HideView();
        AudioManager.instance.btnSound.Play();
    }

    public void ToggleSound()
    {
       
        if (AudioManager.instance.soundState == 0)
        {
            soundOn.SetActive(true);
            soundOff.SetActive(false);
            AudioManager.instance.ToogleSound(true);
        }
        else
        {
            soundOn.SetActive(false);
            soundOff.SetActive(true);
            AudioManager.instance.ToogleSound(false);
        }
    }

    public void ToggleMusic()
    {
       
        if (AudioManager.instance.musicState == 0)
        {
            musicOn.SetActive(true);
            musicOff.SetActive(false);
            AudioManager.instance.ToogleMusic(true);
        }
        else
        {
            musicOn.SetActive(false);
            musicOff.SetActive(true);
            AudioManager.instance.ToogleMusic(false);
        }
    }

    public void ToggleHaptic()
    {

        if (AudioManager.instance.hapticState == 0)
        {
            vibrationOn.SetActive(true);
            vibrationOff.SetActive(false);
            AudioManager.instance.ToogleHaptic(true);
        }
        else
        {
            vibrationOn.SetActive(false);
            vibrationOff.SetActive(true);
            AudioManager.instance.ToogleHaptic(false);
        }
    }

    public void ContactUs()
    {
        AudioManager.instance.btnSound.Play();
        Application.OpenURL(contactUrl);
    }

    public void Rate()
    {
        AudioManager.instance.btnSound.Play();
#if UNITY_IOS
        Application.OpenURL(iosGameUrl);
#elif UNITY_ANDROID
        Application.OpenURL(androidGameUrl);
#endif
        
    }

    public void Term()
    {
        AudioManager.instance.btnSound.Play();
        Application.OpenURL(termUrl);
    }

    public void Policy()
    {
        AudioManager.instance.btnSound.Play();
        Application.OpenURL(privacyUrl);
    }


    public void Restore()
    {
        AudioManager.instance.btnSound.Play();
        IAPManager.instance.RestorePurchases();
       // Debug.Log("Restore");
    }

    public void QuitGame()
    {
        AudioManager.instance.btnSound.Play();
        Application.Quit();
    }

    /// <summary>
    /// 看激励视频领取金币。看完成功回调发放金币。
    /// </summary>
    public void WatchAdsForCoins()
    {
        AudioManager.instance.btnSound.Play();
        if (AdManager.Instance == null)
        {
            Debug.LogWarning("[设置] 广告平台未就绪，无法播放激励视频");
            return;
        }

        int amount = watchAdsCoinAmount > 0 ? watchAdsCoinAmount : 100;
        AdManager.Instance.ShowRewardedVideoAd(
            () =>
            {
                GameManager.Instance.AddCoin(amount);
                Debug.Log("[设置] 看广告领取金币 +" + amount);
            },
            (err) => Debug.LogWarning("[设置] 激励视频未完成：" + err)
        );
    }
}
