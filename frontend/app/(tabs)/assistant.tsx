import React, { useRef, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../src/services/api';
import { useAuth } from '../../src/context/AuthContext';

const COLORS = {
  primary: '#1A1A2E',
  accent: '#E94560',
  gold: '#D4AF37',
  white: '#FFFFFF',
  lightGray: '#F5F5F5',
  gray: '#8E8E93',
  text: '#333333',
};

type Mode = 'shopping' | 'support';
type Msg = { id: string; role: 'user' | 'assistant'; text: string; products?: string[] };

const SUGGESTIONS: Record<Mode, string[]> = {
  shopping: ['Busco zapatillas para correr por menos de 100 €', 'Regalo para un gamer', '¿Qué cafetera me recomiendas?'],
  support: ['¿Dónde está mi último pedido?', 'Quiero devolver un producto', 'Hablar con una persona'],
};

export default function Assistant() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { isAuthenticated } = useAuth();
  const [mode, setMode] = useState<Mode>('shopping');
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Record<Mode, Msg[]>>({ shopping: [], support: [] });
  const conversationIds = useRef<Record<Mode, string | undefined>>({ shopping: undefined, support: undefined });
  const listRef = useRef<FlatList<Msg>>(null);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || loading) return;
    if (mode === 'support' && !isAuthenticated) {
      setMessages((m) => ({ ...m, support: [...m.support, {
        id: `${Date.now()}`, role: 'assistant', text: 'Inicia sesión desde tu Perfil para consultar tus pedidos.' }] }));
      return;
    }
    setInput('');
    setMessages((m) => ({ ...m, [mode]: [...m[mode], { id: `${Date.now()}`, role: 'user', text: message }] }));
    setLoading(true);
    try {
      const call = mode === 'shopping' ? api.assistantChat : api.supportChat;
      const res = await call(message, conversationIds.current[mode]);
      conversationIds.current[mode] = res.conversation_id;
      if (res.actions?.some((a: any) => a.tool === 'add_to_cart')) {
        queryClient.invalidateQueries({ queryKey: ['cart'] });
      }
      setMessages((m) => ({ ...m, [mode]: [...m[mode], {
        id: `${Date.now()}-a`, role: 'assistant', text: res.reply, products: res.products }] }));
    } catch (e: any) {
      setMessages((m) => ({ ...m, [mode]: [...m[mode], {
        id: `${Date.now()}-e`, role: 'assistant', text: 'No he podido responder. Inténtalo de nuevo.' }] }));
    } finally {
      setLoading(false);
      setTimeout(() => listRef.current?.scrollToEnd({ animated: true }), 100);
    }
  };

  const current = messages[mode];

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <Ionicons name="sparkles" size={22} color={COLORS.gold} />
        <Text style={styles.headerTitle}>Asistente IA</Text>
      </View>
      <View style={styles.modeRow}>
        {(['shopping', 'support'] as Mode[]).map((m) => (
          <TouchableOpacity key={m} style={[styles.modeBtn, mode === m && styles.modeBtnActive]} onPress={() => setMode(m)}>
            <Text style={[styles.modeText, mode === m && styles.modeTextActive]}>
              {m === 'shopping' ? 'Compras' : 'Mis pedidos'}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
      <Text style={styles.disclosure}>Estás hablando con una IA. Puedes pedir una persona en cualquier momento.</Text>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
        <FlatList
          ref={listRef}
          data={current}
          keyExtractor={(m) => m.id}
          contentContainerStyle={styles.list}
          ListEmptyComponent={
            <View style={styles.suggestions}>
              {SUGGESTIONS[mode].map((s) => (
                <TouchableOpacity key={s} style={styles.suggestion} onPress={() => send(s)}>
                  <Text style={styles.suggestionText}>{s}</Text>
                </TouchableOpacity>
              ))}
            </View>
          }
          renderItem={({ item }) => (
            <View style={[styles.bubble, item.role === 'user' ? styles.userBubble : styles.aiBubble]}>
              <Text style={item.role === 'user' ? styles.userText : styles.aiText}>{item.text}</Text>
              {item.products?.slice(0, 5).map((pid) => (
                <TouchableOpacity key={pid} style={styles.productLink} onPress={() => router.push(`/product/${pid}`)}>
                  <Ionicons name="pricetag-outline" size={14} color={COLORS.accent} />
                  <Text style={styles.productLinkText}>Ver producto</Text>
                </TouchableOpacity>
              ))}
            </View>
          )}
        />
        {loading && <ActivityIndicator style={{ marginBottom: 8 }} color={COLORS.accent} />}
        <View style={styles.inputRow}>
          <TextInput
            style={styles.input}
            placeholder={mode === 'shopping' ? '¿Qué estás buscando?' : '¿En qué te ayudo?'}
            placeholderTextColor={COLORS.gray}
            value={input}
            onChangeText={setInput}
            onSubmitEditing={() => send(input)}
            returnKeyType="send"
          />
          <TouchableOpacity style={styles.sendBtn} onPress={() => send(input)} disabled={loading}>
            <Ionicons name="send" size={20} color={COLORS.white} />
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.lightGray },
  header: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: COLORS.primary, padding: 16 },
  headerTitle: { color: COLORS.white, fontSize: 20, fontWeight: '700' },
  modeRow: { flexDirection: 'row', backgroundColor: COLORS.primary, paddingHorizontal: 16, paddingBottom: 12, gap: 8 },
  modeBtn: { paddingVertical: 6, paddingHorizontal: 14, borderRadius: 16, backgroundColor: 'rgba(255,255,255,0.1)' },
  modeBtnActive: { backgroundColor: COLORS.accent },
  modeText: { color: COLORS.gray, fontWeight: '600' },
  modeTextActive: { color: COLORS.white },
  disclosure: { fontSize: 12, color: COLORS.gray, textAlign: 'center', paddingVertical: 6 },
  list: { padding: 16, gap: 10, flexGrow: 1 },
  suggestions: { gap: 10, marginTop: 24 },
  suggestion: { backgroundColor: COLORS.white, borderRadius: 12, padding: 14, borderWidth: 1, borderColor: '#E0E0E0' },
  suggestionText: { color: COLORS.text },
  bubble: { maxWidth: '85%', borderRadius: 16, padding: 12 },
  userBubble: { alignSelf: 'flex-end', backgroundColor: COLORS.primary },
  aiBubble: { alignSelf: 'flex-start', backgroundColor: COLORS.white },
  userText: { color: COLORS.white },
  aiText: { color: COLORS.text, lineHeight: 20 },
  productLink: { flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: 6 },
  productLinkText: { color: COLORS.accent, fontWeight: '600', fontSize: 13 },
  inputRow: { flexDirection: 'row', padding: 12, gap: 8, backgroundColor: COLORS.white },
  input: { flex: 1, backgroundColor: COLORS.lightGray, borderRadius: 22, paddingHorizontal: 16, paddingVertical: 10, color: COLORS.text },
  sendBtn: { width: 44, height: 44, borderRadius: 22, backgroundColor: COLORS.accent, alignItems: 'center', justifyContent: 'center' },
});
