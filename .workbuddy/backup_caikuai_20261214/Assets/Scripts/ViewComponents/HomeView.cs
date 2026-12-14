using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

public class HomeView : BaseView
{
    public SliderView sliderView;

    public Text coinTxt;

    public Text starTxt;

    public Text heartTxt;

    public Text heartFullTxt;

    public GameObject addHeart;

    // 侧边悬浮入口：只在首页（Slider 中间页）显示，切换其它页时隐藏
    private GameObject jiliBtn;
    private GameObject cebianBtn;
    private bool sideBtnsVisible = true;

    public override void InitView()
    {
        sliderView.InitView();

        UpdateCoinTxt();
        UpdateStarTxt();
        //heartTxt.text = GameManager.Instance.currentHeart.ToString();

        /*
        if (GameManager.Instance.currentHeart >= 5)
        {
            addHeart.SetActive(false);
            heartFullTxt.gameObject.SetActive(true);
            heartFullTxt.text = "新芽满圃";
        }
        else
        {
            addHeart.SetActive(true);
            heartFullTxt.gameObject.SetActive(false);
        }
         */  
    }

    public void UpdateCoinTxt()
    {
        coinTxt.text = GameManager.Instance.currentCoin.ToString();
    }

    public void UpdateStarTxt()
    {
        starTxt.text = GameManager.Instance.currentStar.ToString();
    }

    public override void Start()
    {
        // 这两个入口挂在 RootNode 下，不在 Slider 的页面里，必须手动跟随首页显隐，
        // 否则会飘在关卡列表/商店等其它页面上。
        Transform root = transform.Find("RootNode");
        if (root == null) root = transform;

        Transform j = FindDeep(root, "jiliBtn");
        Transform c = FindDeep(root, "cebianBtn");
        jiliBtn = j != null ? j.gameObject : null;
        cebianBtn = c != null ? c.gameObject : null;

        RefreshSideButtons(true);
    }

    private static Transform FindDeep(Transform parent, string name)
    {
        if (parent.name == name) return parent;
        for (int i = 0; i < parent.childCount; i++)
        {
            Transform hit = FindDeep(parent.GetChild(i), name);
            if (hit != null) return hit;
        }
        return null;
    }

    // 只在首页（Slider 停稳且停留在中间页）显示两个侧边入口
    private void RefreshSideButtons(bool force)
    {
        bool shouldShow = sliderView != null
            && sliderView.currentState == SliderView.MovingState.IDLE
            && sliderView.currentNodeIndex == sliderView.midleNodeIndex;

        if (!force && shouldShow == sideBtnsVisible) return;
        sideBtnsVisible = shouldShow;

        if (jiliBtn != null) jiliBtn.SetActive(shouldShow);
        if (cebianBtn != null) cebianBtn.SetActive(shouldShow);
    }

    public override void Update()
    {
        //for test
        if (Input.GetKeyUp(KeyCode.C))
        {
            OnButtonConsumePressed();
        }

        if (Input.GetKeyUp(KeyCode.G))
        {
            OnButtonGiveOnePressed();
        }

        if (Input.GetKeyUp(KeyCode.F))
        {
            OnButtonFillPressed();
        }

        if (Input.GetKeyUp(KeyCode.A))
        {
            OnButtonIncreaseMaxPressed();
        }

        if (Input.GetKeyUp(KeyCode.Z))
        {
            GameManager.Instance.livesManager.AddLifeSlots(1, true);
        }

        if (Input.GetKeyUp(KeyCode.I))
        {
            OnButtonInfinitePressed();
        }

        RefreshSideButtons(false);
    }

    public override void ShowView()
    {
        base.ShowView();
        sliderView.ShowMidleNode();
        //AudioManager.instance.btnSound.Play();
    }

    public override void HideView()
    {
        base.HideView();
        AudioManager.instance.btnSound.Play();
    }

    public void OnLivesChanged()
    {
        Debug.Log("Update Lives : " + GameManager.Instance.livesManager.LivesText);
        heartTxt.text = GameManager.Instance.livesManager.LivesText;
        GameManager.Instance.uiManager.storeView.OnLivesChanged();
    }

    public void OnTimeToNextLifeChanged()
    {
        heartFullTxt.text = GameManager.Instance.livesManager.RemainingTimeString;
        GameManager.Instance.uiManager.storeView.OnTimeToNextLifeChanged();
    }

    public void OnButtonConsumePressed()
    {
        if (GameManager.Instance.livesManager.ConsumeLife())
        {
            // Go to your game!
            Debug.Log("A life was consumed and the player can continue!");
            //ResultDisplay.Show(true);
        }
        else
        {
            // Tell player to buy lives, then:
            // LivesManager.GiveOneLife();
            // or
            // LivesManager.FillLives();
            Debug.Log("Not enough lives to play!");
           // ResultDisplay.Show(false);
        }
    }

    public void OnButtonGiveOnePressed()
    {
        GameManager.Instance.livesManager.GiveOneLife();
    }

    public void OnButtonFillPressed()
    {
        GameManager.Instance.livesManager.FillLives();
    }

    public void OnButtonInfinitePressed()
    {
        GameManager.Instance.livesManager.GiveInifinite(30);
    }

    public void OnButtonIncreaseMaxPressed()
    {
        GameManager.Instance.livesManager.AddLifeSlots(1);
        Debug.LogFormat("Max lives is now {0}", GameManager.Instance.livesManager.MaxLives);
    }

    public void OnButtonResetPressed()
    {
        GameManager.Instance.livesManager.ResetPlayerPrefs();
        Debug.LogFormat("Max lives is now {0}", GameManager.Instance.livesManager.MaxLives);
        OnLivesChanged();
        OnTimeToNextLifeChanged();
    }

    public void ShowSetting()
    {
        AudioManager.instance.btnSound.Play();
        GameManager.Instance.uiManager.settingView.ShowView();
    }

    public void ShowShop()
    {
        AudioManager.instance.btnSound.Play();
        sliderView.ShowNodeByIndex(0);
    }

  
}
