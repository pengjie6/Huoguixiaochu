using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

public class HomeLayer : SliderNode
{
    public Text openChestProgressTxt;

    public Image openChestProgressBar;

    public Text luckySpinProgressTxt;

    public Image luckySpinProgressBar;

    public override void InitView()
    {
        openChestProgressTxt.text = GameManager.Instance.currentStar + "/" + GameManager.Instance.gamePlaySetting.openChestNumber;
        luckySpinProgressTxt.text = GameManager.Instance.currentLuckySpinProgress + "/" + GameManager.Instance.gamePlaySetting.luckySpinProgressMax;

        openChestProgressBar.fillAmount = (float)(GameManager.Instance.currentStar) / (float)(GameManager.Instance.gamePlaySetting.openChestNumber);
        luckySpinProgressBar.fillAmount = (float)(GameManager.Instance.currentLuckySpinProgress) / (float)(GameManager.Instance.gamePlaySetting.luckySpinProgressMax);
    }
        // Start is called before the first frame update
        void Start()
    {
        
    }

    // Update is called once per frame
    void Update()
    {
        
    }

    public void PlayGame()
    {
        if (GameManager.Instance.livesManager.lives >= 1)
        {
            Debug.Log("PLAY GAME");
            GameManager.Instance.InitGame();
            GameManager.Instance.uiManager.gameLoadingView.ShowView();
        }
        else
            GameManager.Instance.uiManager.homeView.sliderView.ShowNodeByIndex(0);
    }

    public void OpenChest()
    {
        AudioManager.instance.btnSound.Play();
        if (GameManager.Instance.currentStar >= GameManager.Instance.gamePlaySetting.openChestNumber)
        {
            GameManager.Instance.currentStar -= GameManager.Instance.gamePlaySetting.openChestNumber;
            GameManager.Instance.SaveStar();
            GameManager.Instance.uiManager.homeView.UpdateStarTxt();

            openChestProgressTxt.text = GameManager.Instance.currentStar + "/" + GameManager.Instance.gamePlaySetting.openChestNumber;
            openChestProgressBar.fillAmount = (float)(GameManager.Instance.currentStar) / (float)(GameManager.Instance.gamePlaySetting.openChestNumber);

            GameManager.Instance.uiManager.rewardAchievementView.InitView(GameManager.Instance.gamePlaySetting.openChestReward);
            GameManager.Instance.uiManager.rewardAchievementView.ShowView();
            AudioManager.instance.openGiftSound.Play();
        }
        else
        {
            // 星星不够时以前是完全静默的，玩家会以为按钮坏了，这里给一句提示。
            int need = GameManager.Instance.gamePlaySetting.openChestNumber - GameManager.Instance.currentStar;
            ToastUtil.Show("还差 " + need + " 朵花露才能打开花篮", openChestProgressTxt);
        }
    }

    /// <summary>
    /// 幸运转盘的进度徽章。满进度时开启转盘并清零，未满时提示还差多少局。
    /// </summary>
    public void OpenLuckyWheel()
    {
        AudioManager.instance.btnSound.Play();

        int current = GameManager.Instance.currentLuckySpinProgress;
        int max = GameManager.Instance.gamePlaySetting.luckySpinProgressMax;

        if (max > 0 && current >= max)
        {
            GameManager.Instance.currentLuckySpinProgress = 0;
            PlayerPrefs.SetInt("Spin", 0);
            PlayerPrefs.Save();

            luckySpinProgressTxt.text = "0/" + max;
            luckySpinProgressBar.fillAmount = 0f;

            GameManager.Instance.uiManager.luckyWheelView.InitView();
            GameManager.Instance.uiManager.luckyWheelView.ShowView();
            return;
        }

        ToastUtil.Show("还需赢 " + (max - current) + " 局才能开启花语转盘", luckySpinProgressTxt);
    }
}
