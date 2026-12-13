---
description: Reference for GitHub permanent source link URL format.
tags: [skill, effective-markdown, source-links, github]
---

# GitHub Source Links

**Structure**:

Permalink to commit: `https://github.com/{org}/{repo}/blob/{commit}/{path}#L{start}-L{end}`

Link to branch: `https://github.com/{org}/{repo}/blob/{branch}/{path}#L{start}-L{end}`

- Use main/master for links intended to be used for verification (can immediately identify drift)
- Use link to commit when you want the link to always reliably show the same thing. 

Make sure you know the actual name of the primary branch (main/master)

| Type | Format |
|------|--------|
| Single line | `#L42` |
| Line range | `#L36-L80` |

> [GitHub Docs](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)
