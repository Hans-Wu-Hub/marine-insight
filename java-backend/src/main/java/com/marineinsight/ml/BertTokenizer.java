package com.marineinsight.ml;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public class BertTokenizer {
    private final Map<String, Integer> vocab = new LinkedHashMap<>();
    private final int padId, unkId, clsId, sepId;

    public BertTokenizer(Path vocabFile) throws IOException {
        List<String> lines = Files.readAllLines(vocabFile, StandardCharsets.UTF_8);
        for (int i = 0; i < lines.size(); i++) vocab.put(lines.get(i), i);
        padId = vocab.getOrDefault("[PAD]", 0);
        unkId = vocab.getOrDefault("[UNK]", 100);
        clsId = vocab.getOrDefault("[CLS]", 101);
        sepId = vocab.getOrDefault("[SEP]", 102);
    }

    public int padId() { return padId; }
    public int clsId() { return clsId; }
    public int sepId() { return sepId; }
    public int unkId() { return unkId; }

    public List<Integer> encode(String text, int maxLength) {
        List<Integer> ids = new ArrayList<>();
        ids.add(clsId);
        for (String token : basicTokens(text)) {
            ids.addAll(wordpiece(token));
            if (ids.size() >= maxLength - 1) break;
        }
        if (ids.size() > maxLength - 1) ids = new ArrayList<>(ids.subList(0, maxLength - 1));
        ids.add(sepId);
        return ids;
    }

    private static String clean(String text) {
        String normalized = Normalizer.normalize(text == null ? "" : text, Normalizer.Form.NFD);
        return normalized.replaceAll("\\p{M}", "").toLowerCase(Locale.ROOT);
    }

    private static List<String> basicTokens(String text) {
        String value = clean(text);
        List<String> tokens = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        for (int offset = 0; offset < value.length();) {
            int cp = value.codePointAt(offset);
            offset += Character.charCount(cp);
            if (cp == 0 || cp == 0xfffd || isControl(cp)) continue;
            if (Character.isWhitespace(cp)) { flush(tokens, current); continue; }
            if (isChinese(cp) || isPunctuation(cp)) {
                flush(tokens, current);
                tokens.add(new String(Character.toChars(cp)));
            } else current.appendCodePoint(cp);
        }
        flush(tokens, current);
        return tokens;
    }

    private static void flush(List<String> tokens, StringBuilder current) {
        if (current.length() > 0) { tokens.add(current.toString()); current.setLength(0); }
    }

    private static boolean isControl(int cp) {
        int type = Character.getType(cp);
        return type == Character.CONTROL || type == Character.FORMAT;
    }

    private static boolean isPunctuation(int cp) {
        int type = Character.getType(cp);
        return type == Character.CONNECTOR_PUNCTUATION || type == Character.DASH_PUNCTUATION
                || type == Character.START_PUNCTUATION || type == Character.END_PUNCTUATION
                || type == Character.INITIAL_QUOTE_PUNCTUATION || type == Character.FINAL_QUOTE_PUNCTUATION
                || type == Character.OTHER_PUNCTUATION;
    }

    private static boolean isChinese(int cp) {
        return (cp >= 0x4E00 && cp <= 0x9FFF) || (cp >= 0x3400 && cp <= 0x4DBF)
                || (cp >= 0x20000 && cp <= 0x2A6DF) || (cp >= 0x2A700 && cp <= 0x2B73F)
                || (cp >= 0x2B740 && cp <= 0x2B81F) || (cp >= 0x2B820 && cp <= 0x2CEAF)
                || (cp >= 0xF900 && cp <= 0xFAFF) || (cp >= 0x2F800 && cp <= 0x2FA1F);
    }

    private List<Integer> wordpiece(String token) {
        Integer direct = vocab.get(token);
        if (direct != null) return List.of(direct);
        List<Integer> result = new ArrayList<>();
        int start = 0;
        while (start < token.length()) {
            int end = token.length();
            Integer found = null;
            while (start < end) {
                String piece = token.substring(start, end);
                if (start > 0) piece = "##" + piece;
                found = vocab.get(piece);
                if (found != null) break;
                end--;
            }
            if (found == null) { result.add(unkId); break; }
            result.add(found);
            start = end;
        }
        return result;
    }
}
