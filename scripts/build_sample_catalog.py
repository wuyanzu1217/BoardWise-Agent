"""Reproducible, wholly fictional sample corpus. No external data."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
labels=dict(size='规格',thick='厚度',core='构成',edge='截面',sample='样品',install='安装',brand='标识',colors='颜色',scene='用途',image='图片尺寸',marketing='内容',report='证明',promise='报价/质保',supply='物流',tiles='旧砖翻新',plaster='墙面基层',wet='湿区',joint='拼接',damage='运输损坏',measure='测量',returns='退换',hole='孔径孔距',accessory='配件',load='承重',shape='形状')
topics=dict(size='宽|高度|多高|多长|长度|尺寸|规格|幅面|定制|裁切',thick='厚',core='材料|构成|材质|基材|结构',edge='截面|剖面|侧面',sample='样品|拿样|寄样|小样',install='安装|施工|上墙',brand='贴牌|oem|标识',colors='颜色|花色|纹理',scene='用途|适用|场景',image='主图|像素|分辨率',marketing='文案|卖点|策划',report='报告|证书|环保|甲醛|阻燃|防火|认证',promise='价格|报价|多少钱|几块钱|质保|保修|寿命|包邮',supply='发货|交期|库存|送达|物流',tiles='旧砖|瓷砖|空鼓',plaster='大白墙|掉粉|基层',wet='湿区|浴室|卫生间|阳台|防水|潮湿',joint='锁扣|拼接|接缝',damage='破损|磕坏|货损|划伤|拒收',measure='测量|量尺|怎么量',returns='退货|退换|无理由',hole='孔径|孔距|间距|打穿|盲孔|孔多大',accessory='配件|通用|挂钩',load='承重|挂多重|挂.*kg|挂.*公斤|重物',shape='卷|弯|包柱|曲面|转角')
defs={
'C':('A型饰面板', 'a型饰面板|a型面板|a板|样例a',[
('size','板幅','固定宽度 1000 mm，长度为 2100 或 2500 mm。宽度不支持非标定制。'),
('thick','标称厚度','样例标准厚度为 9 mm。'),
('core','层材构成','教学模型包含聚合物基板、印花膜与透明保护层。'),
('edge','截面','示意图使用单色致密截面；不绘制穿孔。'),
('sample','样品','样品为 80 mm 见方的小方块，每单可申请两块。运费另行确认。'),
('install','安装方式','需在平整干燥的基层上按示例工法粘贴。胶黏剂由施工人员核对。'),
('brand','品牌标识','样例仅使用无品牌包装，不提供贴牌。'),
('colors','饰面色系','演示色为砂白、雾蓝、墨绿三种。'),
('scene','适用空间','样例用途为室内展台及办公室的非承重立面。'),
('image','主图尺寸','演示图使用 1200×1200 像素，竖图使用 1080×1620 像素。'),
('marketing','宣传文案','仅展示尺寸与样品色系；未经验证的性能不作为卖点。'),
('report','证明文件','现有样例不包含任何性能检测报告或环保等级。',True),
('promise','价格与质保','售价和质保尚未设定，请转人工复核。',True),
('supply','交付','样例不承诺库存和送达日期；需人工确认。',True)
]),
'S':('B型复合墙板','b型复合墙板|b型墙板|b板|样例b',[
('size','幅面与尺寸','常规幅面宽 450 或 900 mm，长度 2200 mm；特殊尺寸需确认。'),
('thick','厚度','样例提供 6 mm 与 11 mm 两种厚度。'),
('core','材料说明','虚构结构为矿物填料与树脂混合芯层、表面装饰膜。'),
('colors','表面效果','样例包含云灰、米黄与斑点白三种饰面。'),
('wet','湿区限制','样例仅用于干区；卫生间及其他湿区须专项评估。',True),
('tiles','旧砖翻新','保留原瓷砖前必须确认基层无空鼓及松动；需要施工评估。',True),
('plaster','基层处理','墙面掉粉时应先清理并检查基层牢固度。'),
('joint','拼接方式','样例使用明缝拼接；不提供锁扣。'),
('damage','收货检查','发现货损时先拍照并保存运单，提交人工处理记录。'),
('measure','测量记录','记录每面墙的净宽与净高，并标记门窗位置。'),
('returns','退换规则','此为演示商品；实际退换由订单条款确定，须人工复核。',True),
('sample','样品','样片尺寸为 90×150 mm，可申请色样；不承诺免费运送。'),
('report','质量证明','仅有虚构技术说明，没有认证报告。',True),
('promise','商务确认','报价、承诺交付时间和质保均需人工确认。',True)
]),
'P':('C型展示挂板','c型展示挂板|c型挂板|c板|样例c',[
('size','外形规格','示例挂板幅面为 750×1500 mm，不接受异形裁切。'),
('thick','挂板厚度','标称厚度为 20 mm。'),
('hole','孔位','孔径 12 mm，中心距 60 mm，示意图采用通孔。'),
('accessory','配件匹配','仅使用样例规格配件；第三方挂钩需逐件核对。'),
('load','载荷限制','没有载荷试验数据，禁止据此判断可以挂多少公斤。',True),
('shape','墙面形状','示例仅供平面展示，不支持包柱或曲面。'),
('core','结构示意','教学结构为纤维复合芯板与哑光饰面膜。'),
('edge','边缘','示意图四边做直线收口。'),
('colors','样例颜色','颜色为靛蓝、岩白和浅赭。'),
('scene','使用场合','用于室内展示陈列；不得作为承重墙。'),
('wet','环境限制','开放阳台及潮湿区域不在样例适用范围内。'),
('sample','样品政策','提供纸质色卡；无实物小样。'),
('install','安装','需要先核实墙体和固定件，再由人员确认安装方案。',True),
('returns','退换','演示商品没有实际售后条款，需业务人工确认。',True)
])
}
def build():
    rows=[]; names={}; aliases={}
    for key,(name,alias,entries) in defs.items():
        names[key]=name; aliases[key]=alias
        doc=['# '+name+' · 虚构演示资料','所有数值与规则仅供软件演示，不代表实际产品。']
        for i,(topic,title,fact,*review) in enumerate(entries,1):
            rid=f'{key}{i:02}'; doc+=['',f'## {rid} {title}',fact]
            rows.append(dict(id=rid,product=key,topics=[topic],title=title,quote=fact,answer=fact,
                             review=bool(review and review[0]),source=f'data/sample_{key}.md',loc=f'§ {rid}'))
        (ROOT/f'data/sample_{key}.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
    db=dict(names=names,alias=aliases,topics=topics,labels=labels,width_mm=1000,rows=rows)
    (ROOT/'data/catalog.json').write_text(json.dumps(db,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':build()

