import rehypeShiki from "@shikijs/rehype";
import type { MDXRemoteProps } from "next-mdx-remote/rsc";
import remarkGfm from "remark-gfm";

type MdxOptions = NonNullable<MDXRemoteProps["options"]>["mdxOptions"];

export const mdxOptions: MdxOptions = {
  remarkPlugins: [remarkGfm],
  rehypePlugins: [
    [
      rehypeShiki,
      {
        themes: {
          light: "light-plus",
          dark: "dark-plus",
        },
        // No default color → Shiki emits only CSS vars (no inline
        // token colors), so the dark-theme swap needs no !important.
        defaultColor: false,
      },
    ],
  ],
};
