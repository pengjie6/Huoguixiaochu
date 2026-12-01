using UnityEngine;
using DG.Tweening;

/// <summary>
/// DOTween Modules 引导。
///
/// 背景（抖音小游戏 / WebGL / IL2CPP 必现）：
/// DOTween 在 DOTweenComponent.Awake 里通过反射调用 DG.Tweening.DOTweenModuleUtils.Init()。
/// 这个方法只被反射引用，静态分析看不到调用点，IL2CPP 链接阶段会把方法体裁掉
/// （构建产物 MethodMap.tsv 中该类型只剩 .ctor，没有 Init），导致反射调用时拿到空函数指针，
/// 运行时报 "null function or function signature mismatch"，并打断 requestAnimationFrame 循环。
///
/// 这里做一次直接调用，让 IL2CPP 必须为 Init 生成代码；DOTween 内部的 _initialized 有幂等保护，
/// 重复调用不会重复注册回调。
/// </summary>
public static class DOTweenModulesBootstrap
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    private static void InitModules()
    {
        DOTweenModuleUtils.Init();
    }
}
