using System.Collections;
using System.Collections.Generic;
using UnityEngine;
[System.Serializable]
[CreateAssetMenu(fileName = "RankData")]
//电子邮件puhalskijsemen@gmail.com
//源码网站 开vpn全局模式打开 http://web3incubators.com/
//电报https://t.me/gamecode999
//网页客服 http://web3incubators.com/kefu.html
public class RankData : ScriptableObject
{
    public List<RankDataModel> rankDataList = new List<RankDataModel>();
}

[System.Serializable]

public class RankDataModel
{
    public int rankID;

    public string userName;

    public int score;
}
