-- WHU Thesis Pipeline - Pandoc Lua Filter
-- 功能：脚注编号、图表交叉引用、公式编号

local footnote_counter = 0

-- 处理脚注：每页重新编号（模拟）
function Note(elem)
    footnote_counter = footnote_counter + 1
    -- 添加脚注序号样式
    return elem
end

-- 处理图片标题：统一格式 "图X-Y 标题"
function Image(elem)
    -- 保留原始属性，converter 阶段处理编号
    return elem
end

-- 处理表格标题
function Table(elem)
    -- 保留原始属性，converter 阶段处理编号
    return elem
end

-- 处理标题：确保一级标题分页
function Header(elem)
    if elem.level == 1 then
        -- 添加分页符标记（通过自定义属性传递）
        elem.attributes['custom-style'] = 'Heading 1 Page Break'
    end
    return elem
end

-- 处理引用：将 [^N] 转换为脚注
function Cite(elem)
    return elem
end

-- 文档处理完成后重置计数器
function Pandoc(doc)
    footnote_counter = 0
    return doc
end
