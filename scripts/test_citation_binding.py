import unittest

from citation_binding import bound_outputs, compare_bib, input_conflicts, structured_bib, validate_canonical


class BindingCases(unittest.TestCase):
    def setUp(self):
        self.key="fixture:2026"
        self.expected={"type":"article","fields":{
            "title":"Modulation & Imaging: A Study",
            "author":"García, Ana and 王, 林",
            "journal":"Test Journal","year":"2026","pages":"22–31","volume":"8","number":"7",
            "doi":"10.999999/binding"
        }}
        self.bib=r"""@article{fixture:2026,
    title = {MODULATION \& {Imaging}: A Study},
    author = {Ana Garc{\'i}a and 王, 林},
    journal = {Test Journal}, year = 2026, pages = {22 -- 31},
    volume = {8}, number = {7}, doi = {https://doi.org/10.999999/BINDING}
}"""

    def test_real_rendering_equivalents_are_not_false_conflicts(self):
        compare_bib(self.bib,self.key,self.expected)
        self.assertEqual(bound_outputs({"bibtex":self.bib},self.key,self.expected,"IEEE")["bibtex"],self.bib)

    def test_changed_identity_and_missing_or_invented_fields_are_refused(self):
        for field,bad in [
            ("author",self.bib.replace(r"Ana Garc{\'i}a and 王, 林",r"王, 林 and Ana Garc{\'i}a")),
            ("title",self.bib.replace(": A Study",": Different Study")),
            ("doi",self.bib.replace("BINDING","OTHER")),
            ("volume",self.bib.replace("volume = {8}","volume = {9}")),
            ("number",self.bib.replace("number = {7}, ","")),
            ("pages",self.bib.replace("22 -- 31","21 -- 31")),
            ("url",self.bib.replace("journal =","url = {https://example.invalid/unknown}, journal =")),
        ]:
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,field):
                compare_bib(bad,self.key,self.expected)

    def test_reject_nonentry_content_and_directives_in_output(self):
        for bad in ("extra\n"+self.bib,self.bib+"\nextra",'@preamble{"\\relax"}\n'+self.bib,
                    self.bib+'\n@string{x="y"}'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                compare_bib(bad,self.key,self.expected)

    def test_source_authors_can_have_explicit_truncation_but_canonical_cannot(self):
        fields=dict(self.expected["fields"],author="García, Ana and others")
        self.assertNotIn("author",input_conflicts({"kind":"article","fields":fields},self.expected))
        with self.assertRaisesRegex(ValueError,"完整责任者"):
            validate_canonical({"type":"article","fields":fields},fields["doi"])
        fields["author"]="王, 林 and others"
        self.assertIn("author",input_conflicts({"kind":"article","fields":fields},self.expected))

    def test_generated_modes_share_canonical_and_neutral_mode_is_explicit(self):
        expected={"type":"online","fields":{"title":"A dataset","author":"Doe, Jane","year":"2026"}}
        result=bound_outputs({},self.key,expected,"full-fields",["bibtex","text","latex"])
        compare_bib(result["bibtex"],self.key,expected)
        self.assertIn("A dataset",result["text"])
        self.assertTrue(result["latex"].startswith(r"\bibitem{fixture:2026}"))
        with self.assertRaisesRegex(ValueError,"无可验证"):
            bound_outputs({},self.key,expected,"APA-7",["latex"])
        with self.assertRaisesRegex(ValueError,"确定性"):
            bound_outputs({"text":result["text"].replace("A dataset","Different title")},
                          self.key,expected,"full-fields")

    def test_arxiv_version_and_doi_must_refer_to_same_work(self):
        doi="10.48550/arXiv.2506.99999"
        fields={"title":"Test archive","author":"Doe, Jane","year":"2025","version":"v1",
                "doi":doi,"url":"https://arxiv.org/abs/2506.99999v1"}
        expected={"type":"online","fields":fields}
        validate_canonical(expected,doi)
        for suffix in ("2506.99999","2506.99999v2","2506.99998v1"):
            error={"type":"online","fields":dict(fields,url="https://arxiv.org/abs/"+suffix)}
            with self.subTest(suffix=suffix),self.assertRaises(ValueError):
                validate_canonical(error,doi)
        good=structured_bib(self.key,expected)
        with self.assertRaisesRegex(ValueError,"url"):
            compare_bib(good.replace("2506.99999v1","2506.99999v2"),self.key,expected)


if __name__=="__main__":
    unittest.main()
