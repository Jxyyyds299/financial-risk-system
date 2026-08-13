import requests

def generate_ai_report(company_name, z_score, status, level, metrics_summary, api_key="", model_choice="DeepSeek"):
    """
    大模型路由网关：支持在 DeepSeek 和 OpenAI 之间动态切换
    """
    if api_key:
        prompt = f"""
        你是一名专业的金融信用风控专家。请根据以下企业财务数据进行深度风控诊断：
        企业名称: {company_name}
        Z-Score 得分: {z_score} (评价: {status}, 风险等级: {level})
        关键财务数据概览(万元): {metrics_summary}

        请从以下三个维度输出 250 字左右的专业风控诊断报告：
        1. 偿债与结构风险分析（结合资产负债与营运资金）
        2. 盈利与现金流匹配度
        3. 风控审查核查建议
        """
        
        # 路由逻辑：根据用户选择匹配不同的 API 接口和底层模型
        if model_choice == "DeepSeek":
            url = "https://api.deepseek.com/chat/completions"
            model_name = "deepseek-chat"
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        
        elif model_choice == "OpenAI (ChatGPT)":
            url = "https://api.openai.com/v1/chat/completions"
            model_name = "gpt-3.5-turbo" # 也可换成 gpt-4o-mini
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}

        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            if response.status_code == 200:
                return response.json()['choices'][0]['message']['content']
            else:
                return f"⚠️ API 调用失败: {response.status_code} - {response.text}"
        except Exception as e:
            return f"⚠️ 网络请求异常: {str(e)}"

    # 如果用户没填 API Key，返回系统默认预置简报
    return f"""
    【本地系统·智能风控诊断简报】
    📌 评估标的：{company_name} | Z-Score 得分：{z_score} ({level})

    一、偿债能力与债务结构评估：
    标的企业综合风险级别判定为【{level}】。流动资产与债务规模比率显示，企业营运资金处于{status}状态。

    二、核心风险点与指标监测：
    建议重点排查营运资金与流动负债匹配度，避免短期债务集中到期引发兑付压力。
    """