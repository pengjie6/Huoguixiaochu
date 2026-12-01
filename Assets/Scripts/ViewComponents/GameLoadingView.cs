using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using DG.Tweening;
  //电子邮件puhalskijsemen@gmail.com
//源码网站 开vpn全局模式打开 http://web3incubators.com/
//电报https://t.me/gamecode999
//网页客服 http://web3incubators.com/kefu.html
public class GameLoadingView : BaseView
{
    public RectTransform bgLeft;

    public RectTransform bgRight;

    public RectTransform titleLeft;

    public RectTransform titleRight;

    public override void InitView()
    {

    }

    public override void Start()
    {

    }

    public override void Update()
    {

    }

    public override void ShowView()
    {
        // 抖音小游戏无 Banner 广告，已移除相关调用
        canvasGroup.alpha = 1.0f;

        bgLeft.localPosition = new Vector3(-240, 0, 0);
        bgRight.localPosition = new Vector3(240, 0, 0);
        titleLeft.localPosition = new Vector3(0, 0, 0);
        titleRight.localPosition = new Vector3(0, 0, 0);
        AudioManager.instance.loadingGameSound.Play();

        bgLeft.DOLocalMoveX(-400, 1f).SetRelative(true).SetDelay(0.5f).SetEase(Ease.Linear);
        bgRight.DOLocalMoveX(400, 1f).SetRelative(true).SetDelay(0.5f).SetEase(Ease.Linear);
        titleLeft.DOLocalMoveX(-400, 1f).SetRelative(true).SetDelay(0.5f).SetEase(Ease.Linear);
        titleRight.DOLocalMoveX(400, 1f).SetRelative(true).SetDelay(0.5f).SetEase(Ease.Linear).OnComplete
            (
            () =>
            {
                HideView();
                bgLeft.localPosition = new Vector3(-240, 0, 0);
                bgRight.localPosition = new Vector3(240, 0, 0);
                titleLeft.localPosition = new Vector3(0, 0, 0);
                titleRight.localPosition = new Vector3(0, 0, 0);

            }
            );
    }

    public override void HideView()
    {
        canvasGroup.alpha = 0.0f;
    }
}
