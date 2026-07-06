import { useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

import { Brand } from '@/constants/theme';
import type { CityOut } from '@/lib/api';

export function CitySelect({
  cities,
  value,
  onChange,
}: {
  cities: CityOut[];
  value: string;
  onChange: (city: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');

  const filtered = useMemo(
    () =>
      cities.filter((c) =>
        `${c.name} ${c.state} ${c.region}`.toLowerCase().includes(query.toLowerCase())
      ),
    [cities, query]
  );

  const selected = cities.find((c) => c.name === value);

  return (
    <>
      <Pressable style={styles.trigger} onPress={() => setOpen(true)}>
        <Text style={[styles.triggerText, !selected && styles.placeholder]} numberOfLines={1}>
          {selected ? `${selected.name}, ${selected.state} — ${selected.region}` : 'Select a city'}
        </Text>
        <Ionicons name="chevron-down" size={18} color={Brand.mutedLight} />
      </Pressable>

      <Modal visible={open} animationType="slide" onRequestClose={() => setOpen(false)}>
        <View style={styles.modal}>
          <View style={styles.modalHeader}>
            <Text style={styles.modalTitle}>Select a city</Text>
            <Pressable onPress={() => setOpen(false)} hitSlop={10}>
              <Ionicons name="close" size={24} color={Brand.text} />
            </Pressable>
          </View>
          <View style={styles.searchBox}>
            <Ionicons name="search" size={18} color={Brand.mutedLight} />
            <TextInput
              value={query}
              onChangeText={setQuery}
              placeholder="Search city, state, or region"
              placeholderTextColor={Brand.mutedLight}
              style={styles.searchInput}
              autoFocus
            />
          </View>
          <FlatList
            data={filtered}
            keyExtractor={(item) => `${item.state}-${item.name}`}
            contentContainerStyle={{ paddingBottom: 24 }}
            renderItem={({ item }) => (
              <Pressable
                style={styles.row}
                onPress={() => {
                  onChange(item.name);
                  setOpen(false);
                  setQuery('');
                }}>
                <View>
                  <Text style={styles.rowTitle}>{item.name}</Text>
                  <Text style={styles.rowSub}>
                    {item.state} · {item.region}
                  </Text>
                </View>
                {item.name === value ? (
                  <Ionicons name="checkmark-circle" size={20} color={Brand.primary} />
                ) : null}
              </Pressable>
            )}
          />
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  trigger: {
    minHeight: 48,
    borderWidth: 1,
    borderColor: Brand.border,
    borderRadius: Brand.radius.sm,
    backgroundColor: Brand.surface,
    paddingHorizontal: 14,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  triggerText: {
    color: Brand.text,
    flexShrink: 1,
  },
  placeholder: {
    color: Brand.mutedLight,
  },
  modal: {
    flex: 1,
    backgroundColor: Brand.background,
    paddingTop: 64,
    paddingHorizontal: 20,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '800',
    color: Brand.text,
  },
  searchBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    borderWidth: 1,
    borderColor: Brand.border,
    backgroundColor: Brand.surface,
    borderRadius: Brand.radius.sm,
    paddingHorizontal: 12,
    marginBottom: 12,
  },
  searchInput: {
    flex: 1,
    height: 46,
    color: Brand.text,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: Brand.border,
  },
  rowTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: Brand.text,
  },
  rowSub: {
    color: Brand.mutedLight,
    marginTop: 2,
  },
});
