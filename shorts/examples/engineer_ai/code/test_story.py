import json
import tempfile
import unittest
from pathlib import Path
import story
import timing


class TestCopy(unittest.TestCase):
    def test_teaching_hints(self):
        b = {"画面演示的动作":"演示手指合拢", "只改变的条件":"改高度"}
        _, notes = story.review(b, [], [])
        self.assertIn("贯穿全片的例子", str(notes))
        self.assertIn("结论适用范围", str(notes))
        for row in [{},dict(b,贯穿全片的例子="接笔",结论适用范围="指定仿真环境")]:
            _, notes = story.review(row, [], [])
            self.assertNotIn("贯穿全片的例子", str(notes))
            self.assertNotIn("结论适用范围", str(notes))

    def test_legacy_editorial_data(self):
        original = {"看完能回答的问题":"控制程序的工作原理", "一句话答案":"旧版表述",
                    "一句话结论":"新表述", "只改一个条件再看":"改高度",
                    "点开后能得到什么":"理解手势的切换", "观众可以先判断哪一步":"旧互动",
                    "观众可以讨论的选择":"旧互动", "数字与证据":[{"原话":"示例"}],
                    "提早检查的词":["保证"]}
        brief = story.normalize_brief(original)
        self.assertEqual(brief["想讲清的事"],"控制程序的工作原理")
        self.assertEqual(brief["一句话结论"],"新表述")
        self.assertEqual(brief["标题和封面承诺的内容"],"理解手势的切换")
        self.assertNotIn("旧互动", brief.values())
        for k in ("数字与证据","提早检查的词"):
            self.assertEqual(brief[k],original[k])
        _,notes=story.review(original,[],[])
        self.assertIn("结论适用范围",str(notes))
        self.assertNotIn("待填写「想讲清的事」",str(notes))

    def test_audience_prompt_is_only_an_editorial_hint(self):
        shot = dict(镜号="3",素材="G",画面="指令",剪辑="放大")
        source = dict(编号="G",署名="作者",使用说明="核对",权利与限制="内部",本地文件="本地")
        for line in ("猜猜", "你觉得", "你猜", "你知道吗", "大家想一想", "你怎么看", "评论区，聊聊"):
            with self.subTest(line=line):
                errors,notes=story.review({},[dict(shot,口播=line)],[source])
                self.assertFalse(errors)
                self.assertIn(f"镜 3「{line}」改由讲解者直接描述",str(notes))
        _,notes=story.review({},[dict(shot,口播="程序按顺序切换手势。")],[source])
        self.assertNotIn("改由讲解者",str(notes))

    def test_plan_keys_match_template(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'目录'
            story.make_folder(folder)
            root = Path(__file__).resolve().parent.parent
            for name in ("第一眼审阅卡.md", "成片验收单.md"):
                self.assertEqual((folder / name).read_bytes(), (root / "下一期模板" / name).read_bytes())
                self.assertIn("无阴影", (folder / name).read_text(encoding="utf-8"))
            created = json.loads((folder/'选题.json').read_text('utf8'))
            template = json.loads((root/'下一期模板'/'选题.json').read_text('utf8'))
            sample = json.loads((root/'样例'/'选题.json').read_text('utf8'))
            self.assertEqual(created,template)
            for data in (created,template,sample):
                self.assertEqual(list(data),list(story.BRIEF))
                self.assertEqual(list(data)[-2:],["数字与证据","提早检查的词"])
                self.assertTrue(all(isinstance(v,str) for v in list(data.values())[:-2]))
                self.assertTrue(all(isinstance(v,list) for v in list(data.values())[-2:]))

    def test_new_folder_only(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'新项目'
            story.make_folder(folder)
            with self.assertRaises(FileExistsError):
                story.make_folder(folder)

    def test_caption_repeats_headline(self):
        b={"标题":"机械手转笔。","封面主句":"机械手转笔"}
        _,notes=story.review(b,[],[])
        self.assertIn("标题与封面主句完全相同",str(notes))
        self.assertIn("标题与封面待补",str(notes))

    def test_first_glance_is_editorial(self):
        b={"标题":"机械手转笔", "标题单独传达的内容":"机械手能让笔连续旋转"}
        _,notes=story.review(b,[],[])
        self.assertIn("值得留意的细节",str(notes))
        self.assertIn("标题和封面承诺的内容",str(notes))
        b.update({"值得留意的细节":"只读取一次相机数据", "标题和封面承诺的内容":"展示手势的切换"})
        _,notes=story.review(b,[],[])
        self.assertNotIn("标题与封面待补",str(notes))

    def test_broken_source(self):
        b={"第一句":"掉笔了。"}
        a={"镜号":"1","口播":"掉笔了。","素材":"X9","画面":"手"}
        errors, notes=story.review(b,[a],[])
        self.assertIn("X9", str(errors))

    def test_conditional_claim(self):
        fact=dict(原话="节约一千倍",性质="思想实验",素材="G",适用条件="等质量")
        _,notes=story.review({"数字与证据":[fact]},[],[{"编号":"G"}])
        self.assertIn("未标明前提",str(notes))

    def test_explicit_flags(self):
        row=dict(镜号="1",口播="将要爆发。",素材="G",画面="示意")
        _,notes=story.review({"提早检查的词":["爆发"]},[row],[{"编号":"G"}])
        self.assertIn("将要爆发",str(notes))


class TestAlignment(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(镜号="1",口播="再试。"),dict(镜号="2",口播="89.2%！")]
        self.cues=timing.parse_srt("1\n00:00:00,010 --> 00:00:00,720\n再试\n\n2\n00:00:00,900 --> 00:00:01,300\n89.2%")

    def test_fractional_tail(self):
        t=timing.build(self.rows,self.cues,72001,48000)
        self.assertEqual((t['frames'],t['shots'][-1]['out_frame']),(46,46))

    def test_moved_cut(self):
        self.rows[1]["入点偏移帧"]="-3"
        t=timing.build(self.rows,self.cues,96000,48000)
        self.assertEqual(t['shots'][1]['in_frame'],24)
        self.assertEqual(self.cues[1]['start_ms'],900)
        self.rows[1]["入点偏移帧"]="-10"
        with self.assertRaises(ValueError):
            timing.build(self.rows,self.cues,96000,48000)

    def test_no_invented_timing(self):
        self.rows[1]['口播']="892%"
        with self.assertRaises(ValueError):
            timing.build(self.rows,self.cues,96000,48000)

    def test_captions_past_audio(self):
        with self.assertRaises(ValueError):
            timing.build(self.rows,self.cues,48000,48000)

    def test_overlap(self):
        with self.assertRaises(ValueError):
            timing.parse_srt("1\n00:00:00,000 --> 00:00:00,600\n一\n\n2\n00:00:00,500 --> 00:00:01,000\n二")

    def test_early_or_missing_result(self):
        keys=[dict(关键词="89.2%",发声毫秒="1100",画面毫秒="800"),dict(关键词="90%")]
        result=timing.reveals(keys,self.cues)
        self.assertEqual(len(result[0]['review']),2)
        self.assertIsNone(result[1]['cue_ms'])
        self.assertIn("待听校",str(result[1]['review']))


if __name__ == "__main__":
    unittest.main()
